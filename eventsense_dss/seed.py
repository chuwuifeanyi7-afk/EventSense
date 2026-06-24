import random
import math
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import bcrypt
from eventsense_dss.db import (
    init_db, SessionLocal, User, Vendor, Event, VendorRating, HistoricalCostData, Payment
)

CATEGORIES = [
    'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
    'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers'
]

EVENT_TYPES = ['Wedding', 'Birthday', 'Funeral']

# Cost per guest base rates (scaled by 8x)
CATERER_COST_PER_GUEST = {'Wedding': 280.0, 'Funeral': 200.0, 'Birthday': 160.0}
DRINK_COST_PER_GUEST = {'Wedding': 120.0, 'Funeral': 80.0, 'Birthday': 64.0}

# Base rates for fixed services (scaled by 8x)
DJ_BASE = {'Wedding': 8000.0, 'Birthday': 4800.0, 'Funeral': 3200.0}
MC_BASE = {'Wedding': 9600.0, 'Birthday': 4000.0, 'Funeral': 2400.0}
LIGHTS_BASE = {'Wedding': 6400.0, 'Birthday': 3200.0, 'Funeral': 1600.0}
DECOR_BASE = {'Wedding': 24000.0, 'Birthday': 8000.0, 'Funeral': 6400.0}

# Realistic company name fragments to avoid duplicate patterns
VENDOR_NAMES = {
    'Decorators': [
        "Chic Floral & Designs", "Elite Backdrop Artists", "Dream Weavers Events", "Grandeur Luxe Decor",
        "Blossom & Vine Co.", "Royal Drapery and Staging", "Minimalist Chic Staging", "Vivid Theme Planners",
        "Modernist Draping & Lighting", "Aesthetic Ambience", "Velvet & Lace Designs", "Rustic Charm Rentals"
    ],
    'DJs': [
        "Sound Wave Beats", "DJ Inferno & Crew", "Echo Entertainment", "Beat Master Productions",
        "Acoustic Vibes DJ", "Groove Syndicate", "Rhythm & Harmony DJs", "Spin Wizard Services",
        "Sonic Fusion Sounds", "Platinum Turntables"
    ],
    'Caterers': [
        "Gourmet Delight Catering", "Savoury Fusion Chefs", "Silver Plate Caterers", "Harvest Table Events",
        "Royal Feast Banquets", "Golden Ladle Caterers", "Bespoke Cuisine", "Rustic Spoon Catering",
        "Sweet & Savoury Platters", "Elite Buffet Services", "Heritage Banquet Kitchens", "Urban Grill Caterers",
        "Green Valley Organic Catering", "Fine Dine Events", "Ocean Breeze Seafood Caterers"
    ],
    'MCs': [
        "Mic Master hostings", "Vibrant Voices MC", "The Event Host Specialist", "Jovial Jerry Emcee",
        "Elegant Eloquence MC", "Stage Presence Hosts", "Dynamic Voice Entertainment", "Crown Toastmasters",
        "Stella Hostings", "The Charismatic MC"
    ],
    'Security': [
        "Iron Shield Protection", "Vanguard Event Security", "Elite Guard Services", "Securitas Prime Eventing",
        "Safe Haven Guards", "Sentinel Security Systems", "Patriot Watchmen", "ProTect Force",
        "Apex Security Guards", "Alliance Patrol"
    ],
    'Ushers': [
        "Steward & Ushering Elite", "Graceful Guides Ushering", "Pinnacle Guest Stewards", "Luxe Guest Coordinators",
        "Royal Welcomers", "Beacon Ushering Services", "Unity Event Stewards", "Gentle Guides",
        "Premier Hosts & Ushers", "Harmony Guest Logistics"
    ],
    'Light Engineers': [
        "Lumen & Laser Productions", "Apex Lighting & Rigging", "Neon Glow Engineers", "Spectra Light Designs",
        "Aura Ambient Lighting", "ProBeam Stage Tech", "Horizon Illumination", "Spark & Beam Production",
        "Flash & Beam Engineers", "Starlit Illumination"
    ],
    'Drink Suppliers': [
        "Nectar & Vine Beverages", "The Liquid Caterer", "Elite Bar Supplies", "Vintage Cellar Distributors",
        "Bubbles & Hops Services", "Thirst Quenchers Co.", "Royal Pour Distributing", "Pure Sip Juices & Cocktails",
        "Toast Beverage Supply", "Premium Spirits & Softs"
    ],
    'Event Centers': [
        "The Grand Plaza Hall", "Crystal Palace Convention Center", "Sunset Garden Pavilion", "Lakeside Banquet Manor",
        "The Royal Ballroom", "Metropolitan Event Center", "Regency Garden Hall", "Orchard View Estate",
        "Oasis Banquet Lounge", "The Apex Atrium", "Meridian Conference Center", "Crown Plaza Pavilions",
        "Golden Gate Manor", "Oceanic View Banquet Hall", "Heritage Castle Pavilion"
    ]
}

def hash_password(password: str) -> str:
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode('utf-8')

def seed_database(db: Session):
    print("Starting seeding process with ~100 vendors and 150+ events...")
    
    # 1. Seed Users
    print("Seeding Users...")
    planner_pw = hash_password("planner123")
    client_pw = hash_password("client123")
    vendor_pw = hash_password("vendor123")
    demo_pw = hash_password("demo123")
    
    planner = User(username="alice_planner", email="planner@eventsense.com", password_hash=planner_pw, role="planner")
    client = User(username="bob_client", email="client@eventsense.com", password_hash=client_pw, role="client")
    vendor_user = User(username="charlie_vendor", email="vendor@eventsense.com", password_hash=vendor_pw, role="vendor")
    demo_planner = User(username="demo_planner", email="demo_planner@eventsense.com", password_hash=demo_pw, role="planner")
    demo_client = User(username="demo_client", email="demo_client@eventsense.com", password_hash=demo_pw, role="client")
    demo_vendor = User(username="demo_vendor", email="demo_vendor@eventsense.com", password_hash=demo_pw, role="vendor")
    
    db.add_all([planner, client, vendor_user, demo_planner, demo_client, demo_vendor])
    db.commit()
    db.refresh(planner)
    
    # 2. Seed Vendors (approx. 102 vendors total)
    print("Seeding Vendors (~100 total)...")
    vendors_list = []
    
    for cat in CATEGORIES:
        names = VENDOR_NAMES.get(cat, [f"{cat} Vendor {i}" for i in range(1, 12)])
        for name in names:
            # Set base cost variation according to category
            base_costs_map = {
                'Decorators': random.randint(12000, 36000),
                'DJs': random.randint(3200, 9600),
                'Caterers': random.randint(16000, 40000),
                'MCs': random.randint(2400, 12000),
                'Security': random.randint(2400, 6400),
                'Ushers': random.randint(1600, 4800),
                'Light Engineers': random.randint(2400, 8000),
                'Drink Suppliers': random.randint(8000, 24000),
                'Event Centers': random.randint(24000, 120000)
            }
            v = Vendor(
                name=name,
                category=cat,
                base_cost=base_costs_map[cat],
                rating_score=round(random.uniform(2.8, 5.0), 2),
                reliability_score=round(random.uniform(2.8, 5.0), 2)
            )
            db.add(v)
            vendors_list.append(v)
            
    db.commit()
    
    # Group vendors by category for selection during event generation
    vendors_by_cat = {cat: [] for cat in CATEGORIES}
    for v in vendors_list:
        db.refresh(v)
        vendors_by_cat[v.category].append(v)
        
    # 3. Seed 150 Events
    print("Seeding 150 Events with non-linear costs and vendor rating logs...")
    
    all_events_to_create = []
    for e_type in EVENT_TYPES:
        for idx in range(1, 51):  # 50 Wedding, 50 Birthday, 50 Funeral = 150 total
            all_events_to_create.append((e_type, idx))
            
    random.shuffle(all_events_to_create)
    start_date = datetime.now() - timedelta(days=730)
    
    for count, (event_type, idx) in enumerate(all_events_to_create):
        # Different ranges for guest counts depending on event profile
        if event_type == 'Wedding':
            guest_count = random.randint(100, 800)
        elif event_type == 'Birthday':
            guest_count = random.randint(50, 300)
        else:  # Funeral
            guest_count = random.randint(150, 1000)
            
        location_factor = round(random.uniform(0.8, 1.8), 2)
        event_date = start_date + timedelta(days=count * 4 + random.randint(0, 3))
        
        event = Event(
            user_id=planner.id,
            name=f"{event_type} Event #{idx}",
            event_type=event_type,
            guest_count=guest_count,
            location_factor=location_factor,
            total_budget=0.0,
            event_date=event_date.date()
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        
        total_estimate = 0.0
        total_actual = 0.0
        
        for cat in CATEGORIES:
            fixed_base = 0.0
            scaling_component = 0.0
            step_component = 0.0
            
            # Mathematical formulation matches seeding strategy
            if cat == 'Event Centers':
                if guest_count <= 150:
                    fixed_base = 20000.0
                elif guest_count <= 500:
                    fixed_base = 48000.0
                else:
                    fixed_base = 96000.0
            elif cat == 'Caterers':
                fixed_base = 6400.0
                c_per_guest = CATERER_COST_PER_GUEST[event_type]
                discount = 1.0 - 0.05 * math.log(guest_count / 50.0)
                scaling_component = guest_count * c_per_guest * discount
            elif cat == 'Drink Suppliers':
                scaling_component = guest_count * DRINK_COST_PER_GUEST[event_type]
            elif cat == 'Security':
                step_component = max(1, guest_count // 75) * 1600.0
            elif cat == 'Ushers':
                step_component = max(1, guest_count // 75) * 960.0
            elif cat == 'DJs':
                fixed_base = DJ_BASE[event_type]
            elif cat == 'MCs':
                fixed_base = MC_BASE[event_type]
            elif cat == 'Light Engineers':
                fixed_base = LIGHTS_BASE[event_type]
            elif cat == 'Decorators':
                fixed_base = DECOR_BASE[event_type]
                scaling_component = 120.0 * (guest_count ** 0.7)
                
            epsilon = random.uniform(-0.08, 0.12)
            estimated_cost = (fixed_base + scaling_component + step_component) * location_factor
            estimated_cost = round(estimated_cost, 2)
            
            vendor = random.choice(vendors_by_cat[cat])
            vendor_deviation = random.uniform(-0.04, 0.06)
            actual_cost = estimated_cost * (1.0 + vendor_deviation + epsilon)
            actual_cost = round(actual_cost, 2)
            
            cost_dev_pct = round(((actual_cost - estimated_cost) / estimated_cost) * 100.0, 2)
            
            hist_item = HistoricalCostData(
                event_id=event.id,
                vendor_id=vendor.id,
                vendor_category=cat,
                estimated_cost=estimated_cost,
                actual_cost=actual_cost
            )
            db.add(hist_item)
            
            rating = round(random.uniform(3.0, 5.0), 2)
            reliability_rating = round(random.uniform(3.0, 5.0), 2)
            
            rating_item = VendorRating(
                vendor_id=vendor.id,
                event_id=event.id,
                rating=rating,
                cost_deviation=cost_dev_pct,
                reliability_rating=reliability_rating,
                comments=f"Delivered {cat} services with deviation of {cost_dev_pct}%."
            )
            db.add(rating_item)
            
            total_estimate += estimated_cost
            total_actual += actual_cost
            
        event.total_budget = round(total_estimate, 2)
        event.actual_cost = round(total_actual, 2)
        db.commit()

    # 4. Assign vendor users to vendors
    print("Assigning vendor users to vendor profiles...")
    # Reload users to get fresh IDs
    db.refresh(vendor_user)
    db.refresh(demo_vendor)
    if vendors_list:
        first_vendor = db.query(Vendor).first()
        if first_vendor:
            first_vendor.user_id = vendor_user.id
            db.commit()

    # 5. Seed status values on HistoricalCostData for the assigned vendor
    print("Seeding assignment statuses...")
    vendor_assignments = db.query(HistoricalCostData).filter(
        HistoricalCostData.vendor_id == first_vendor.id
    ).limit(3).all()
    statuses = ['in_progress', 'pending', 'completed']
    for i, assn in enumerate(vendor_assignments):
        assn.status = statuses[i % len(statuses)]
    db.commit()

    # 6. Seed payment records for the assigned vendor
    print("Seeding payment records...")
    payment_refs = ["TRX-9921", "TRX-8842"]
    payment_amounts = [1250000.00, 450000.00]
    payment_statuses = ['paid', 'pending']
    for i, assn in enumerate(vendor_assignments[:2]):
        pay = Payment(
            vendor_id=first_vendor.id,
            event_id=assn.event_id,
            amount=payment_amounts[i],
            status=payment_statuses[i],
            reference=payment_refs[i],
            created_at=datetime.utcnow() - timedelta(days=30 - i * 15)
        )
        db.add(pay)
    db.commit()
        
    print(f"Successfully seeded {len(all_events_to_create)} events and 100+ vendors.")

if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        seed_database(session)
