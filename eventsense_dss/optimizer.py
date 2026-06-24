import math
import numpy as np
from sqlalchemy.orm import Session
from scipy.optimize import milp, Bounds, LinearConstraint
from eventsense_dss.db import Vendor
from eventsense_dss.scorer import VendorScoringEngine
from eventsense_dss.estimator import BudgetEstimationEngine

CATEGORIES = [
    'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
    'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers'
]

class LPOptimizationEngine:
    @staticmethod
    def optimize_budget(db: Session, budget: float, guest_count: int, location_factor: float, event_type: str = 'Wedding', min_score_threshold: float = 0.0) -> dict:
        """
        Solves the Mixed-Integer Linear Programming problem to select exactly one vendor per category
        such that the total cost is minimized and lies within the budget, and each vendor exceeds the score threshold.
        """
        # Calculate scale factor for vendor cost adjustment
        scale_factor = math.sqrt(guest_count / 100.0)
        
        # 1. Fetch all vendors and filter by scoring threshold
        all_vendors = db.query(Vendor).all()
        eligible_vendors = []
        
        for v in all_vendors:
            score = VendorScoringEngine.calculate_vendor_score(db, v.id)
            if score >= min_score_threshold:
                # Calculate specific cost for this vendor under this event's parameters
                v_cost = float(v.base_cost) * scale_factor * location_factor
                eligible_vendors.append({
                    "id": v.id,
                    "name": v.name,
                    "category": v.category,
                    "cost": round(v_cost, 2),
                    "score": score
                })
        
        if not eligible_vendors:
            return {"status": "Infeasible", "message": "No vendors meet the rating threshold"}
        
        # Group vendor indices by category
        vendor_by_cat = {cat: [] for cat in CATEGORIES}
        for idx, v in enumerate(eligible_vendors):
            vendor_by_cat[v["category"]].append(idx)
            
        # Verify that each category has at least one eligible vendor
        for cat, indices in vendor_by_cat.items():
            if not indices:
                return {
                    "status": "Infeasible",
                    "message": f"No eligible vendors available in category: {cat}"
                }
        
        n_variables = len(eligible_vendors)
        
        # Objective coefficient vector c (Minimize total cost)
        c = np.array([v["cost"] for v in eligible_vendors], dtype=float)
        
        # Constraint matrices and vectors
        # 1. Exactly one vendor per category: A_eq * x = b_eq
        # For 9 categories, we have 9 rows in A_eq. Each row has 1s for vendors in that category, 0s elsewhere.
        A_eq = np.zeros((len(CATEGORIES), n_variables))
        for row_idx, cat in enumerate(CATEGORIES):
            for var_idx in vendor_by_cat[cat]:
                A_eq[row_idx, var_idx] = 1.0
                
        # 2. Budget constraint: c^T * x <= budget
        A_ub = c.copy().reshape(1, -1)
        
        # Combine all constraints for scipy.optimize.milp
        # milp expects constraints in the form: lb <= A * x <= ub
        # For category equality constraints: 1.0 <= A_eq * x <= 1.0
        # For budget inequality constraint: 0.0 <= A_ub * x <= budget
        A_combined = np.vstack([A_eq, A_ub])
        
        # lower bounds for constraints
        constraint_lb = np.array([1.0] * len(CATEGORIES) + [0.0])
        # upper bounds for constraints
        constraint_ub = np.array([1.0] * len(CATEGORIES) + [float(budget)])
        
        constraints = LinearConstraint(A_combined, constraint_lb, constraint_ub)
        
        # Variable bounds (binary decision variables: 0 <= x_i <= 1)
        bounds = Bounds(np.zeros(n_variables), np.ones(n_variables))
        
        # All variables are binary (0 or 1) to select exactly one vendor per category
        integrality = np.ones(n_variables, dtype=int)
        
        # Run scipy MILP solver
        res = milp(c=c, bounds=bounds, constraints=constraints, integrality=integrality)
        
        if res.status != 0:
            return {
                "status": "Infeasible",
                "message": f"Optimization failed. Solver status: {res.message}"
            }
            
        # Extract selected vendors
        selected_vendors = []
        total_cost = 0.0
        total_score = 0.0
        
        for idx, val in enumerate(res.x):
            if val > 0.5:  # Binary variable selected
                v_data = eligible_vendors[idx]
                selected_vendors.append(v_data)
                total_cost += v_data["cost"]
                total_score += v_data["score"]
                
        # Run estimate internally for the same event parameters to compute real savings vs average estimate
        estimated_total = float(budget)
        try:
            estimate_result = BudgetEstimationEngine.estimate_budget(db, event_type, guest_count, location_factor)
            estimated_total = estimate_result.get("total_estimated_cost", float(budget))
        except Exception:
            estimated_total = float(budget)

        budget_headroom = round(float(budget) - total_cost, 2)
        note = None
        if budget_headroom > 3 * total_cost:
            note = "Budget ceiling significantly exceeds estimated costs for this event -- consider a lower budget to see optimization in effect."

        return {
            "status": "Optimal",
            "selected_vendors": selected_vendors,
            "total_optimized_cost": round(total_cost, 2),
            "estimated_total_cost": round(estimated_total, 2),
            "average_vendor_score": round(total_score / len(CATEGORIES), 2),
            "budget_headroom": budget_headroom,
            "savings_vs_estimate": round(estimated_total - total_cost, 2),
            "note": note
        }
