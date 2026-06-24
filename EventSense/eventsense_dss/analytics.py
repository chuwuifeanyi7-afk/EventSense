from sqlalchemy.orm import Session
from sqlalchemy import func, case
from eventsense_dss.db import Event, Vendor, HistoricalCostData, OptimizationResult
from eventsense_dss.scorer import VendorScoringEngine

class AnalyticsEngine:
    @staticmethod
    def get_event_type_cost_trends(db: Session) -> list:
        """
        Computes cost trends by event type: counts, average budgets, and average actual costs.
        """
        results = db.query(
            Event.event_type,
            func.count(Event.id).label('event_count'),
            func.avg(Event.total_budget).label('avg_budget'),
            func.avg(Event.actual_cost).label('avg_actual_cost')
        ).group_by(Event.event_type).all()
        
        trends = []
        for r in results:
            trends.append({
                "event_type": r.event_type,
                "event_count": r.event_count,
                "avg_budget": round(float(r.avg_budget or 0.0), 2),
                "avg_actual_cost": round(float(r.avg_actual_cost or 0.0), 2),
                "variance": round(float((r.avg_budget or 0.0) - (r.avg_actual_cost or 0.0)), 2)
            })
        return trends

    @staticmethod
    def get_vendor_rankings(db: Session, category: str = None) -> list:
        """
        Computes vendor rankings based on their performance scores.
        """
        query = db.query(Vendor)
        if category:
            query = query.filter(Vendor.category == category)
        vendors = query.all()
        
        ranked_vendors = []
        for v in vendors:
            score = VendorScoringEngine.calculate_vendor_score(db, v.id)
            ranked_vendors.append({
                "vendor_id": v.id,
                "name": v.name,
                "category": v.category,
                "base_cost": float(v.base_cost),
                "score": score
            })
            
        # Sort by score descending
        ranked_vendors.sort(key=lambda x: x["score"], reverse=True)
        return ranked_vendors

    @staticmethod
    def get_optimization_savings_summary(db: Session) -> dict:
        """
        Computes overall optimization savings: total runs, average optimized savings, total savings.
        Compares optimized_value against total_estimated_cost for each optimization run.
        """
        opt_runs = db.query(OptimizationResult).all()
        total_savings = 0.0
        
        for run in opt_runs:
            est = float(run.total_estimated_cost)
            opt = float(run.optimized_value)
            total_savings += est - opt
            
        total_runs = len(opt_runs)
        return {
            "total_optimization_runs": total_runs,
            "total_savings_realized": round(total_savings, 2),
            "avg_savings_per_run": round(total_savings / total_runs, 2) if total_runs > 0 else 0.0
        }

    @staticmethod
    def get_event_budget_variance(db: Session, event_id: int) -> dict:
        """
        Calculates budget vs actual cost variance for a specific event.
        """
        event = db.query(Event).filter(Event.id == event_id).first()
        if not event:
            raise ValueError(f"Event with id {event_id} not found")
            
        actual_total = db.query(func.sum(HistoricalCostData.actual_cost)).\
            filter(HistoricalCostData.event_id == event_id).scalar()
            
        actual = float(actual_total) if actual_total is not None else float(event.actual_cost or 0.0)
        budget = float(event.total_budget)
        variance = budget - actual
        variance_pct = (variance / budget) * 100.0 if budget > 0 else 0.0
        
        # Category breakdown of estimates vs actuals
        breakdown = []
        costs = db.query(HistoricalCostData).filter(HistoricalCostData.event_id == event_id).all()
        for c in costs:
            breakdown.append({
                "category": c.vendor_category,
                "estimated": float(c.estimated_cost),
                "actual": float(c.actual_cost),
                "variance": float(c.estimated_cost) - float(c.actual_cost)
            })
            
        return {
            "event_id": event.id,
            "event_name": event.name,
            "event_type": event.event_type,
            "budget": budget,
            "actual_cost": round(actual, 2),
            "variance": round(variance, 2),
            "variance_percentage": round(variance_pct, 2),
            "category_variance_breakdown": breakdown
        }
