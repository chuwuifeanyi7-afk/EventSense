import os
from sqlalchemy.orm import Session
from eventsense_dss.db import init_db, SessionLocal, Event, Vendor
from eventsense_dss.seed import seed_database
from eventsense_dss.estimator import BudgetEstimationEngine
from eventsense_dss.optimizer import LPOptimizationEngine
from eventsense_dss.analytics import AnalyticsEngine
from eventsense_dss.scorer import VendorScoringEngine

def run_dss_demo():
    print("=" * 60)
    print("EventSense Decision Support System - Demonstration Runner")
    print("=" * 60)
    
    # 1. Initialize DB and Seed Data
    db_file = "C:/Users/USER/Documents/EventSense/eventsense.db"
    if os.path.exists(db_file):
        print(f"Removing old database file {db_file} to ensure fresh run.")
        try:
            os.remove(db_file)
        except Exception as e:
            print(f"Could not remove database file: {e}")
            
    print("\n--- Phase 1: Database Initialization & Seeding ---")
    init_db()
    
    with SessionLocal() as db:
        seed_database(db)
        
        # Verify event count
        n_events = db.query(Event).count()
        n_vendors = db.query(Vendor).count()
        print(f"Seeded {n_events} historical events and {n_vendors} vendors in DB.")
        
        # 2. Run Budget Estimation
        print("\n--- Phase 2: Budget Estimation Engine ---")
        event_type = "Wedding"
        guest_count = 250
        location_factor = 1.2
        print(f"Calculating budget estimate for a new {event_type} event:")
        print(f"  Guest Count: {guest_count}")
        print(f"  Location Factor: {location_factor}")
        
        estimate = BudgetEstimationEngine.estimate_budget(
            db=db,
            event_type=event_type,
            guest_count=guest_count,
            location_factor=location_factor
        )
        
        print("\nEstimated Cost Breakdown by Vendor Category:")
        for category, est_cost in estimate["category_breakdown"].items():
            print(f"  - {category:<20}: ${est_cost:,.2f}")
        print(f"Total Estimated Budget: ${estimate['total_estimated_cost']:,.2f}")
        
        # 3. Run Vendor Scoring
        print("\n--- Phase 3: Vendor Scoring Engine ---")
        # Fetch a few vendors and print their scores
        test_vendors = db.query(Vendor).limit(3).all()
        for v in test_vendors:
            score = VendorScoringEngine.calculate_vendor_score(db, v.id)
            print(f"Vendor: {v.name:<20} | Category: {v.category:<15} | Profile Rating: {float(v.rating_score):.2f}/5.0 | DSS Score: {score}/100")
            
        # 4. Run Optimization Engine (MILP)
        print("\n--- Phase 4: Linear Programming Optimization Engine ---")
        budget_limit = 22000.0
        print(f"Optimizing vendor selection under a hard budget limit of ${budget_limit:,.2f}...")
        
        opt_result = LPOptimizationEngine.optimize_budget(
            db=db,
            budget=budget_limit,
            guest_count=guest_count,
            location_factor=location_factor,
            min_score_threshold=50.0  # Require at least score 50
        )
        
        if opt_result["status"] == "Optimal":
            print("\nOptimal Vendor Configuration Found:")
            for v in opt_result["selected_vendors"]:
                print(f"  - {v['category']:<20}: {v['name']:<25} (Cost: ${v['cost']:,.2f}, Rating Score: {v['score']:.1f}/100)")
            print(f"Total Optimized Cost: ${opt_result['total_optimized_cost']:,.2f}")
            print(f"Average Vendor Quality Score: {opt_result['average_vendor_score']:.1f}/100")
            print(f"Savings Realized Against Target Budget Limit: ${opt_result['optimization_savings']:,.2f}")
        else:
            print(f"Optimization Status: {opt_result['status']}")
            print(f"Details: {opt_result['message']}")
            
        # 5. Run Analytics Engine
        print("\n--- Phase 5: Analytics Engine ---")
        print("Fetching general DSS analytics trends:")
        trends = AnalyticsEngine.get_event_type_cost_trends(db)
        for t in trends:
            print(f"  Event Type: {t['event_type']:<10} | Count: {t['event_count']:<3} | Avg Budget: ${t['avg_budget']:,.2f} | Avg Actual Cost: ${t['avg_actual_cost']:,.2f} | Avg Variance: ${t['variance']:,.2f}")
            
        savings_summary = AnalyticsEngine.get_optimization_savings_summary(db)
        print(f"\nOptimization Savings Summary:")
        print(f"  Total Runs Checked: {savings_summary['total_optimization_runs']}")
        print(f"  Total Cumulative Savings Realized: ${savings_summary['total_savings_realized']:,.2f}")
        
        # Specific event budget vs actual variance
        test_event_id = 1
        variance_data = AnalyticsEngine.get_event_budget_variance(db, test_event_id)
        print(f"\nSpecific Event Variance Analysis (Event #{test_event_id} - '{variance_data['event_name']}'):")
        print(f"  Event Type: {variance_data['event_type']}")
        print(f"  Total Budget: ${variance_data['budget']:,.2f}")
        print(f"  Total Actual Cost: ${variance_data['actual_cost']:,.2f}")
        print(f"  Variance: ${variance_data['variance']:,.2f} ({variance_data['variance_percentage']}%)")

    print("\n" + "=" * 60)
    print("Demonstration Completed Successfully!")
    print("=" * 60)

if __name__ == "__main__":
    run_dss_demo()
