from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth import get_db, RoleChecker
from eventsense_dss.db import User, Vendor, Event, HistoricalCostData, Payment
from eventsense_dss.scorer import VendorScoringEngine

router = APIRouter(prefix="/vendor", dependencies=[Depends(RoleChecker(["vendor"]))])

def _get_vendor(db: Session, current_user: User):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    if not vendor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor profile not found")
    return vendor

@router.get("/profile")
def get_vendor_profile(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["vendor"]))):
    vendor = _get_vendor(db, current_user)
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

@router.get("/allocations")
def get_vendor_allocations(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["vendor"]))):
    vendor = _get_vendor(db, current_user)
    from eventsense_dss.db import OptimizationAllocation
    allocs = db.query(OptimizationAllocation).filter(OptimizationAllocation.vendor_id == vendor.id).all()
    results = []
    for a in allocs:
        results.append({
            "allocation_id": a.id,
            "optimization_result_id": a.optimization_result_id,
            "allocated_cost": float(a.allocated_cost)
        })
    return results

@router.get("/assignments")
def get_vendor_assignments(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["vendor"]))):
    vendor = _get_vendor(db, current_user)
    rows = db.query(HistoricalCostData, Event).join(
        Event, HistoricalCostData.event_id == Event.id
    ).filter(
        HistoricalCostData.vendor_id == vendor.id
    ).all()
    results = []
    for hcd, evt in rows:
        results.append({
            "id": hcd.id,
            "event_id": evt.id,
            "event_name": evt.name,
            "event_date": evt.event_date.isoformat(),
            "role": hcd.vendor_category,
            "status": hcd.status or 'pending',
            "estimated_cost": float(hcd.estimated_cost),
            "actual_cost": float(hcd.actual_cost),
            "location": evt.location_factor
        })
    return results

@router.patch("/assignments/{assignment_id}/status")
def update_assignment_status(
    assignment_id: int,
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["vendor"]))
):
    vendor = _get_vendor(db, current_user)
    hcd = db.query(HistoricalCostData).filter(
        HistoricalCostData.id == assignment_id,
        HistoricalCostData.vendor_id == vendor.id
    ).first()
    if not hcd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    new_status = body.get("status")
    if new_status not in ("pending", "in_progress", "completed"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
    hcd.status = new_status
    db.commit()
    return {"id": hcd.id, "status": hcd.status}

@router.get("/payments")
def get_vendor_payments(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["vendor"]))):
    vendor = _get_vendor(db, current_user)
    pays = db.query(Payment).filter(Payment.vendor_id == vendor.id).order_by(Payment.created_at.desc()).all()
    results = []
    for p in pays:
        results.append({
            "id": p.id,
            "date": p.created_at.strftime("%b %d, %Y"),
            "reference": p.reference,
            "amount": float(p.amount),
            "status": p.status
        })
    return results
