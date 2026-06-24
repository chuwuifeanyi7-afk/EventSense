from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, joinedload

from app.auth import get_db, get_current_user
from app.routes import public, planner, client, vendor
from eventsense_dss.db import Event, User, Vendor as VendorModel
from eventsense_dss.scorer import VendorScoringEngine

app = FastAPI(
    title="EventSense API",
    description="Decision Support System API for Event Cost Estimation, Budget Optimization, and Vendor Performance.",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include sub-routers with prefixes
app.include_router(public.router, tags=["Public"])
app.include_router(planner.router, tags=["Planner"])
app.include_router(client.router, tags=["Client"])
app.include_router(vendor.router, tags=["Vendor"])

@app.get("/", tags=["Info"])
def info():
    return RedirectResponse(url="/Homepage.html")

@app.get("/events", tags=["Events"])
def list_events(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == 'planner':
        events = db.query(Event).options(joinedload(Event.user)).all()
    elif current_user.role == 'client':
        events = db.query(Event).options(joinedload(Event.user)).filter(Event.user_id == current_user.id).all()
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    result = []
    for e in events:
        result.append({
            "id": e.id, "name": e.name, "event_type": e.event_type,
            "guest_count": e.guest_count, "total_budget": float(e.total_budget),
            "event_date": str(e.event_date), "actual_cost": float(e.actual_cost) if e.actual_cost else None,
            "location_factor": float(e.location_factor),
            "created_at": str(e.created_at), "user_id": e.user_id,
            "created_by": e.user.full_name or e.user.username if e.user else None
        })
    return result

@app.get("/events/{event_id}", tags=["Events"])
def get_event(event_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if current_user.role == 'planner' or (current_user.role == 'client' and event.user_id == current_user.id):
        return event
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

@app.get("/vendors", tags=["Vendors"])
def list_vendors(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    vendors = db.query(VendorModel).all()
    result = []
    for v in vendors:
        score = VendorScoringEngine.calculate_vendor_score(db, v.id)
        result.append({"id": v.id, "name": v.name, "category": v.category, "base_cost": float(v.base_cost), "score": score})
    return result

@app.get("/vendors/{vendor_id}", tags=["Vendors"])
def get_vendor(vendor_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    vendor = db.query(VendorModel).filter(VendorModel.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found")
    score = VendorScoringEngine.calculate_vendor_score(db, vendor.id)
    return {"id": vendor.id, "name": vendor.name, "category": vendor.category, "base_cost": float(vendor.base_cost), "rating_score": float(vendor.rating_score), "reliability_score": float(vendor.reliability_score), "score": score}

@app.get("/api/status", tags=["Info"])
def api_status():
    return {
        "app": "EventSense Decision Support System Backend",
        "docs": "/docs",
        "status": "online"
    }

# Serve static HTML files from the app/ directory
app.mount("/", StaticFiles(directory="app", html=True), name="static")
