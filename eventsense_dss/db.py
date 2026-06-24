from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DECIMAL, Enum, Date, ForeignKey, Text, TIMESTAMP, CheckConstraint, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from eventsense_dss.config import DATABASE_URL

Base = declarative_base()

# 1. Users Table
class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True)
    email = Column(String(100), nullable=False, unique=True)
    full_name = Column(String(150), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum('planner', 'client', 'vendor', name='user_roles'), nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    events = relationship("Event", back_populates="user")
    estimates = relationship("BudgetEstimate", back_populates="user")
    vendor_profile = relationship("Vendor", back_populates="user", uselist=False)

# 2. Vendors Table
class Vendor(Base):
    __tablename__ = 'vendors'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    name = Column(String(100), nullable=False)
    category = Column(Enum(
        'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
        'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers',
        name='vendor_categories'
    ), nullable=False)
    base_cost = Column(DECIMAL(10, 2), nullable=False)
    rating_score = Column(DECIMAL(3, 2), nullable=False, default=0.00)
    reliability_score = Column(DECIMAL(3, 2), nullable=False, default=0.00)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint('rating_score >= 0.00 AND rating_score <= 5.00', name='chk_vendor_rating'),
        CheckConstraint('reliability_score >= 0.00 AND reliability_score <= 5.00', name='chk_vendor_reliability'),
    )

    user = relationship("User", back_populates="vendor_profile")
    ratings = relationship("VendorRating", back_populates="vendor")
    historical_costs = relationship("HistoricalCostData", back_populates="vendor")
    allocations = relationship("OptimizationAllocation", back_populates="vendor")
    payments = relationship("Payment", back_populates="vendor")

# 3. Events Table
class Event(Base):
    __tablename__ = 'events'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='RESTRICT'), nullable=False)
    name = Column(String(150), nullable=False)
    event_type = Column(Enum('Wedding', 'Birthday', 'Funeral', name='event_types'), nullable=False)
    guest_count = Column(Integer, nullable=False)
    location_factor = Column(DECIMAL(3, 2), nullable=False, default=1.00)
    total_budget = Column(DECIMAL(12, 2), nullable=False)
    actual_cost = Column(DECIMAL(12, 2), nullable=True)
    event_date = Column(Date, nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint('guest_count >= 50 AND guest_count <= 1000', name='chk_event_guest_count'),
        CheckConstraint('location_factor >= 0.50 AND location_factor <= 2.50', name='chk_event_location_factor'),
    )

    user = relationship("User", back_populates="events")
    ratings = relationship("VendorRating", back_populates="event")
    historical_costs = relationship("HistoricalCostData", back_populates="event")
    estimates = relationship("BudgetEstimate", back_populates="event")
    optimization_results = relationship("OptimizationResult", back_populates="event")

# 4. Vendor Ratings Table
class VendorRating(Base):
    __tablename__ = 'vendor_ratings'
    id = Column(Integer, primary_key=True, autoincrement=True)
    vendor_id = Column(Integer, ForeignKey('vendors.id', ondelete='CASCADE'), nullable=False)
    event_id = Column(Integer, ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    rating = Column(DECIMAL(3, 2), nullable=False)
    cost_deviation = Column(DECIMAL(5, 2), nullable=False)
    reliability_rating = Column(DECIMAL(3, 2), nullable=False)
    comments = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint('rating >= 0.00 AND rating <= 5.00', name='chk_rating_value'),
        CheckConstraint('reliability_rating >= 0.00 AND reliability_rating <= 5.00', name='chk_reliability_rating'),
    )

    vendor = relationship("Vendor", back_populates="ratings")
    event = relationship("Event", back_populates="ratings")

# 5. Historical Cost Data Table
class HistoricalCostData(Base):
    __tablename__ = 'historical_cost_data'
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(Integer, ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    vendor_id = Column(Integer, ForeignKey('vendors.id', ondelete='CASCADE'), nullable=False)
    vendor_category = Column(Enum(
        'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
        'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers',
        name='hist_vendor_categories'
    ), nullable=False)
    estimated_cost = Column(DECIMAL(10, 2), nullable=False)
    actual_cost = Column(DECIMAL(10, 2), nullable=False)
    status = Column(String(20), nullable=False, default='pending')

    event = relationship("Event", back_populates="historical_costs")
    vendor = relationship("Vendor", back_populates="historical_costs")

# 6. Budget Estimates Table
class BudgetEstimate(Base):
    __tablename__ = 'budget_estimates'
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(Integer, ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    estimated_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='RESTRICT'), nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    event = relationship("Event", back_populates="estimates")
    user = relationship("User", back_populates="estimates")
    details = relationship("BudgetEstimateDetail", back_populates="estimate", cascade="all, delete-orphan")

# 7. Budget Estimate Details Table
class BudgetEstimateDetail(Base):
    __tablename__ = 'budget_estimate_details'
    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_estimate_id = Column(Integer, ForeignKey('budget_estimates.id', ondelete='CASCADE'), nullable=False)
    vendor_category = Column(Enum(
        'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
        'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers',
        name='detail_vendor_categories'
    ), nullable=False)
    estimated_cost = Column(DECIMAL(10, 2), nullable=False)

    estimate = relationship("BudgetEstimate", back_populates="details")

# 8. Optimization Results Table
class OptimizationResult(Base):
    __tablename__ = 'optimization_results'
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(Integer, ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    total_estimated_cost = Column(DECIMAL(12, 2), nullable=False)
    optimized_value = Column(DECIMAL(12, 2), nullable=False)
    solved_at = Column(TIMESTAMP, default=datetime.utcnow)

    event = relationship("Event", back_populates="optimization_results")
    allocations = relationship("OptimizationAllocation", back_populates="result", cascade="all, delete-orphan")

# 9. Optimization Allocations Table
class OptimizationAllocation(Base):
    __tablename__ = 'optimization_allocations'
    id = Column(Integer, primary_key=True, autoincrement=True)
    optimization_result_id = Column(Integer, ForeignKey('optimization_results.id', ondelete='CASCADE'), nullable=False)
    vendor_id = Column(Integer, ForeignKey('vendors.id', ondelete='RESTRICT'), nullable=False)
    allocated_cost = Column(DECIMAL(10, 2), nullable=False)

    result = relationship("OptimizationResult", back_populates="allocations")
    vendor = relationship("Vendor", back_populates="allocations")


# 10. Payments Table
class Payment(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    vendor_id = Column(Integer, ForeignKey('vendors.id', ondelete='CASCADE'), nullable=False)
    event_id = Column(Integer, ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    amount = Column(DECIMAL(12, 2), nullable=False)
    status = Column(Enum('paid', 'pending', name='payment_status'), nullable=False, default='pending')
    reference = Column(String(50), nullable=False, unique=True)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    vendor = relationship("Vendor", back_populates="payments")

# Database engine and session creator
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
    # Migrate existing tables
    with engine.connect() as conn:
        from sqlalchemy import inspect
        inspector = inspect(engine)
        hcd_cols = [c['name'] for c in inspector.get_columns('historical_cost_data')]
        if 'status' not in hcd_cols:
            conn.execute(text("ALTER TABLE historical_cost_data ADD COLUMN status VARCHAR(20) DEFAULT 'pending' NOT NULL"))
        v_cols = [c['name'] for c in inspector.get_columns('vendors')]
        if 'user_id' not in v_cols:
            conn.execute(text("ALTER TABLE vendors ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE SET NULL"))
        conn.commit()
