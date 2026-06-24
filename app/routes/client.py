from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth import get_db, RoleChecker
from eventsense_dss.db import User, Event, Vendor, HistoricalCostData
from eventsense_dss.scorer import VendorScoringEngine

router = APIRouter(prefix="/client", dependencies=[Depends(RoleChecker(["client"]))])

@router.get("/events")
def list_client_events(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["client"]))):
    # Clients can see all events (or we can filter by user_id if they own them)
    # Let's return events linked to this client
    events = db.query(Event).filter(Event.user_id == current_user.id).all()
    return events

@router.get("/events/{event_id}")
def get_client_event(event_id: int, db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["client"]))):
    event = db.query(Event).filter(Event.id == event_id, Event.user_id == current_user.id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found or access denied"
        )
    return event

@router.get("/vendors/assigned")
def list_assigned_vendors(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["client"]))):
    vendor_ids = db.query(HistoricalCostData.vendor_id).join(
        Event, HistoricalCostData.event_id == Event.id
    ).filter(Event.user_id == current_user.id).distinct().subquery()
    vendors = db.query(Vendor).filter(Vendor.id.in_(vendor_ids)).all()
    result = []
    for v in vendors:
        score = VendorScoringEngine.calculate_vendor_score(db, v.id)
        # Get all event names this vendor is assigned to for this client
        event_names = db.query(Event.name).join(
            HistoricalCostData, HistoricalCostData.event_id == Event.id
        ).filter(
            HistoricalCostData.vendor_id == v.id,
            Event.user_id == current_user.id
        ).distinct().all()
        result.append({
            "id": v.id,
            "name": v.name,
            "category": v.category,
            "base_cost": float(v.base_cost),
            "rating_score": float(v.rating_score),
            "reliability_score": float(v.reliability_score),
            "score": score,
            "assigned_events": [e[0] for e in event_names]
        })
    return result

@router.get("/vendors")
def list_vendors(db: Session = Depends(get_db)):
    vendors = db.query(Vendor).all()
    result = []
    for v in vendors:
        score = VendorScoringEngine.calculate_vendor_score(db, v.id)
        result.append({
            "id": v.id,
            "name": v.name,
            "category": v.category,
            "base_cost": float(v.base_cost),
            "score": score
        })
    return result

@router.get("/vendors/{vendor_id}")
def get_vendor(vendor_id: int, db: Session = Depends(get_db)):
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found")
    score = VendorScoringEngine.calculate_vendor_score(db, vendor.id)
    return {
        "id": vendor.id,
        "name": vendor.name,
        "category": vendor.category,
        "base_cost": float(vendor.base_cost),
        "rating_score": float(vendor.rating_score),
        "reliability_score": float(vendor.reliability_score),
        "score": score
    }
