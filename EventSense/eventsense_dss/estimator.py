import math
from sqlalchemy.orm import Session
from sqlalchemy import func
from eventsense_dss.db import HistoricalCostData, Event

CATEGORIES = [
    'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
    'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers'
]

# Fallbacks in case there is no historical data yet
DEFAULT_BASE_COSTS = {
    'Wedding': {
        'Decorators': 24000.0, 'DJs': 8000.0, 'Caterers': 64000.0, 'MCs': 9600.0, 'Security': 4800.0,
        'Ushers': 3200.0, 'Light Engineers': 6400.0, 'Drink Suppliers': 24000.0, 'Event Centers': 64000.0
    },
    'Birthday': {
        'Decorators': 8000.0, 'DJs': 4800.0, 'Caterers': 24000.0, 'MCs': 4000.0, 'Security': 1600.0,
        'Ushers': 1600.0, 'Light Engineers': 3200.0, 'Drink Suppliers': 9600.0, 'Event Centers': 24000.0
    },
    'Funeral': {
        'Decorators': 6400.0, 'DJs': 3200.0, 'Caterers': 40000.0, 'MCs': 2400.0, 'Security': 3200.0,
        'Ushers': 2400.0, 'Light Engineers': 1600.0, 'Drink Suppliers': 16000.0, 'Event Centers': 32000.0
    }
}

class BudgetEstimationEngine:
    @staticmethod
    def estimate_budget(db: Session, event_type: str, guest_count: int, location_factor: float) -> dict:
        """
        Calculates estimated cost for each vendor category and total cost based on historical actual costs.
        Formula:
            scale_factor = sqrt(guest_count / 100)
            final_cost = base_cost * scale_factor * location_factor
        """
        if event_type not in ['Wedding', 'Birthday', 'Funeral']:
            raise ValueError(f"Invalid event type: {event_type}")
        
        # Calculate scale factor
        scale_factor = math.sqrt(guest_count / 100.0)
        
        estimates = {}
        total_estimated = 0.0
        
        for category in CATEGORIES:
            # Query average historical actual cost for this event type and category
            avg_cost = db.query(func.avg(HistoricalCostData.actual_cost)).\
                join(Event, HistoricalCostData.event_id == Event.id).\
                filter(Event.event_type == event_type).\
                filter(HistoricalCostData.vendor_category == category).\
                scalar()
            
            # Use average if it exists and is > 0, otherwise fallback to defaults
            if avg_cost is not None and float(avg_cost) > 0:
                base_cost = float(avg_cost)
            else:
                base_cost = DEFAULT_BASE_COSTS[event_type].get(category, 1000.0)
            
            # Apply formula
            final_cost = round(base_cost * scale_factor * float(location_factor), 2)
            estimates[category] = final_cost
            total_estimated += final_cost
            
        return {
            "category_breakdown": estimates,
            "total_estimated_cost": round(total_estimated, 2),
            "scale_factor": round(scale_factor, 4),
            "location_factor": float(location_factor)
        }
