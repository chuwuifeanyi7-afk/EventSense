from sqlalchemy.orm import Session
from sqlalchemy import func
from eventsense_dss.db import Vendor, VendorRating

class VendorScoringEngine:
    @staticmethod
    def calculate_vendor_score(db: Session, vendor_id: int) -> float:
        """
        Calculates normalized vendor score (0-100 scale).
        Formula:
            Score = 0.4 * pricing_consistency + 0.6 * average_rating_score
        """
        vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
        if not vendor:
            raise ValueError(f"Vendor with id {vendor_id} not found")
        
        # Query rating stats from vendor_ratings
        stats = db.query(
            func.avg(VendorRating.rating),
            func.avg(func.abs(VendorRating.cost_deviation))
        ).filter(VendorRating.vendor_id == vendor_id).first()
        
        avg_rating, avg_abs_deviation = stats
        
        # Determine average rating out of 100
        if avg_rating is not None:
            avg_rating_100 = float(avg_rating) * 20.0
        else:
            # Fallback to the vendor's profile rating
            avg_rating_100 = float(vendor.rating_score) * 20.0
            
        # Determine pricing consistency out of 100
        if avg_abs_deviation is not None:
            # High deviation means low consistency. E.g., 5% average deviation means 95 consistency.
            pricing_consistency = max(0.0, 100.0 - float(avg_abs_deviation))
        else:
            # If no deviation log exists, assume perfect consistency (100)
            pricing_consistency = 100.0
            
        # Final weighted score
        final_score = 0.4 * pricing_consistency + 0.6 * avg_rating_100
        return round(final_score, 2)
    
    @staticmethod
    def score_all_vendors(db: Session) -> dict:
        """
        Computes and returns scores for all vendors in the database.
        """
        vendors = db.query(Vendor).all()
        scores = {}
        for v in vendors:
            scores[v.id] = VendorScoringEngine.calculate_vendor_score(db, v.id)
        return scores
