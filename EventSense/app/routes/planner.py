from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload
from app.auth import get_db, RoleChecker
from eventsense_dss.db import User, Event, OptimizationResult, OptimizationAllocation
from eventsense_dss.estimator import BudgetEstimationEngine
from eventsense_dss.optimizer import LPOptimizationEngine
from eventsense_dss.analytics import AnalyticsEngine

router = APIRouter(prefix="/planner", dependencies=[Depends(RoleChecker(["planner"]))])

# DTOs
class EstimateRequest(BaseModel):
    event_type: str = Field(..., description="Wedding, Birthday, or Funeral")
    guest_count: int = Field(..., ge=50, le=1000)
    location_factor: float = Field(1.0, ge=0.5, le=2.5)

class OptimizeRequest(BaseModel):
    budget: float = Field(..., gt=0.0)
    guest_count: int = Field(..., ge=50, le=1000)
    location_factor: float = Field(1.0, ge=0.5, le=2.5)
    event_type: str = Field('Wedding', description="Wedding, Birthday, or Funeral")
    min_score_threshold: float = Field(0.0, ge=0.0, le=100.0)
    event_id: int | None = Field(None, description="Optional event id to persist the optimization result")

class EventCreate(BaseModel):
    name: str
    event_type: str
    guest_count: int = Field(..., ge=50, le=1000)
    location_factor: float = Field(1.0, ge=0.5, le=2.5)
    total_budget: float
    event_date: date

# DSS API Endpoints
@router.post("/estimate")
def get_estimate(req: EstimateRequest, db: Session = Depends(get_db)):
    try:
        result = BudgetEstimationEngine.estimate_budget(
            db=db,
            event_type=req.event_type,
            guest_count=req.guest_count,
            location_factor=req.location_factor
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/optimize")
def get_optimization(req: OptimizeRequest, db: Session = Depends(get_db)):
    result = LPOptimizationEngine.optimize_budget(
        db=db,
        budget=req.budget,
        guest_count=req.guest_count,
        location_factor=req.location_factor,
        event_type=req.event_type,
        min_score_threshold=req.min_score_threshold
    )
    if result.get("status") == "Infeasible":
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=result.get("message"))

    if req.event_id and result.get("status") == "Optimal":
        opt_row = OptimizationResult(
            event_id=req.event_id,
            total_estimated_cost=result.get("estimated_total_cost", 0),
            optimized_value=result.get("total_optimized_cost", 0)
        )
        db.add(opt_row)
        db.flush()
        for v in result.get("selected_vendors", []):
            db.add(OptimizationAllocation(
                optimization_result_id=opt_row.id,
                vendor_id=v["id"],
                allocated_cost=v["cost"]
            ))
        db.commit()

    return result

@router.get("/analytics/{event_id}")
def get_event_analytics(event_id: int, db: Session = Depends(get_db)):
    try:
        result = AnalyticsEngine.get_event_budget_variance(db, event_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.get("/analytics-summary")
def get_general_analytics(db: Session = Depends(get_db)):
    trends = AnalyticsEngine.get_event_type_cost_trends(db)
    savings = AnalyticsEngine.get_optimization_savings_summary(db)
    return {
        "cost_trends_by_type": trends,
        "optimization_savings_summary": savings
    }

# Event API Endpoints
@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(event_in: EventCreate, db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["planner"]))):
    if event_in.event_type not in ['Wedding', 'Birthday', 'Funeral']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid event type")
        
    new_event = Event(
        user_id=current_user.id,
        name=event_in.name,
        event_type=event_in.event_type,
        guest_count=event_in.guest_count,
        location_factor=event_in.location_factor,
        total_budget=event_in.total_budget,
        event_date=event_in.event_date
    )
    db.add(new_event)
    db.commit()
    db.refresh(new_event)
    return new_event

@router.get("/events")
def list_events(db: Session = Depends(get_db)):
    events = db.query(Event).all()
    return events

@router.get("/events/{event_id}")
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).options(joinedload(Event.user)).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return {
        "id": event.id, "name": event.name, "event_type": event.event_type,
        "guest_count": event.guest_count, "total_budget": float(event.total_budget),
        "event_date": str(event.event_date), "actual_cost": float(event.actual_cost) if event.actual_cost else None,
        "location_factor": float(event.location_factor),
        "created_at": str(event.created_at), "user_id": event.user_id,
        "created_by": event.user.full_name or event.user.username if event.user else None
    }
