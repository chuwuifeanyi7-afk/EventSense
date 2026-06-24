# EventSense Database Design & Seeding Strategy

This document details the database design for the **EventSense** Decision Support System (DSS). It includes the complete MySQL schema, a textual relationship diagram, and a structured seed data generation strategy.

---

## 1. Entity Relationships Diagram (Text/Mermaid)

The schema establishes foreign keys and check constraints to guarantee structural integrity and facilitate LP optimizations and analytical queries.

```mermaid
erDiagram
    USERS {
        int id PK
        varchar username UK
        varchar email UK
        varchar password_hash
        enum role
        timestamp created_at
    }

    VENDORS {
        int id PK
        varchar name
        enum category
        decimal base_cost
        decimal rating_score
        decimal reliability_score
        timestamp created_at
    }

    EVENTS {
        int id PK
        int user_id FK
        varchar name
        enum event_type
        int guest_count
        decimal location_factor
        decimal total_budget
        decimal actual_cost
        date event_date
        timestamp created_at
    }

    VENDOR_RATINGS {
        int id PK
        int vendor_id FK
        int event_id FK
        decimal rating
        decimal cost_deviation
        decimal reliability_rating
        text comments
        timestamp created_at
    }

    HISTORICAL_COST_DATA {
        int id PK
        int event_id FK
        int vendor_id FK
        enum vendor_category
        decimal estimated_cost
        decimal actual_cost
    }

    BUDGET_ESTIMATES {
        int id PK
        int event_id FK
        int estimated_by_user_id FK
        timestamp created_at
    }

    BUDGET_ESTIMATE_DETAILS {
        int id PK
        int budget_estimate_id FK
        enum vendor_category
        decimal estimated_cost
    }

    OPTIMIZATION_RESULTS {
        int id PK
        int event_id FK
        decimal total_estimated_cost
        decimal optimized_value
        timestamp solved_at
    }

    OPTIMIZATION_ALLOCATIONS {
        int id PK
        int optimization_result_id FK
        int vendor_id FK
        decimal allocated_cost
    }

    USERS ||--o{ EVENTS : creates
    EVENTS ||--o{ VENDOR_RATINGS : rated_at
    VENDORS ||--o{ VENDOR_RATINGS : receives
    EVENTS ||--o{ HISTORICAL_COST_DATA : references
    VENDORS ||--o{ HISTORICAL_COST_DATA : services
    EVENTS ||--o{ BUDGET_ESTIMATES : has
    USERS ||--o{ BUDGET_ESTIMATES : generates
    BUDGET_ESTIMATES ||--|{ BUDGET_ESTIMATE_DETAILS : details
    EVENTS ||--o{ OPTIMIZATION_RESULTS : optimized_in
    OPTIMIZATION_RESULTS ||--|{ OPTIMIZATION_ALLOCATIONS : allocates
    VENDORS ||--o{ OPTIMIZATION_ALLOCATIONS : assigned_in
```

---

## 2. MySQL Schema (DDL)

```sql
-- Create Database
CREATE DATABASE IF NOT EXISTS eventsense_db;
USE eventsense_db;

-- 1. Users Table (Authentication and Authorization)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('Planner', 'Admin') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Vendors Table
CREATE TABLE vendors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category ENUM(
        'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
        'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers'
    ) NOT NULL,
    base_cost DECIMAL(10,2) NOT NULL,
    rating_score DECIMAL(3,2) NOT NULL DEFAULT 0.00,
    reliability_score DECIMAL(3,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_vendor_rating CHECK (rating_score BETWEEN 0.00 AND 5.00),
    CONSTRAINT chk_vendor_reliability CHECK (reliability_score BETWEEN 0.00 AND 5.00),
    INDEX idx_vendor_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Events Table (Constraint: guest_count 50 - 1000)
CREATE TABLE events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    event_type ENUM('Wedding', 'Birthday', 'Funeral') NOT NULL,
    guest_count INT NOT NULL,
    location_factor DECIMAL(3,2) NOT NULL DEFAULT 1.00,
    total_budget DECIMAL(12,2) NOT NULL,
    actual_cost DECIMAL(12,2) DEFAULT NULL,
    event_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
    CONSTRAINT chk_event_guest_count CHECK (guest_count BETWEEN 50 AND 1000),
    CONSTRAINT chk_event_location_factor CHECK (location_factor BETWEEN 0.50 AND 2.50),
    INDEX idx_event_type (event_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Vendor Ratings Table
CREATE TABLE vendor_ratings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_id INT NOT NULL,
    event_id INT NOT NULL,
    rating DECIMAL(3,2) NOT NULL,
    cost_deviation DECIMAL(5,2) NOT NULL, -- percentage e.g. -5.20% or +12.50%
    reliability_rating DECIMAL(3,2) NOT NULL,
    comments TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (vendor_id) REFERENCES vendors(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    CONSTRAINT chk_rating_value CHECK (rating BETWEEN 0.00 AND 5.00),
    CONSTRAINT chk_reliability_rating CHECK (reliability_rating BETWEEN 0.00 AND 5.00),
    INDEX idx_rating_vendor (vendor_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Historical Cost Data Table (For baseline estimation training)
CREATE TABLE historical_cost_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT NOT NULL,
    vendor_id INT NOT NULL,
    vendor_category ENUM(
        'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
        'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers'
    ) NOT NULL,
    estimated_cost DECIMAL(10,2) NOT NULL,
    actual_cost DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (vendor_id) REFERENCES vendors(id) ON DELETE CASCADE,
    INDEX idx_hist_category_event (vendor_category, event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Budget Estimates Table (For storing generated estimator baselines)
CREATE TABLE budget_estimates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT NOT NULL,
    estimated_by_user_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (estimated_by_user_id) REFERENCES users(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Budget Estimate Details Table (Breakdown per vendor category)
CREATE TABLE budget_estimate_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    budget_estimate_id INT NOT NULL,
    vendor_category ENUM(
        'Decorators', 'DJs', 'Caterers', 'MCs', 'Security', 
        'Ushers', 'Light Engineers', 'Drink Suppliers', 'Event Centers'
    ) NOT NULL,
    estimated_cost DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (budget_estimate_id) REFERENCES budget_estimates(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Optimization Results Table (LP Optimization Inputs/Outputs metadata)
CREATE TABLE optimization_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT NOT NULL,
    total_estimated_cost DECIMAL(12,2) NOT NULL,
    optimized_value DECIMAL(12,2) NOT NULL, -- Maximized system score sum
    solved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Optimization Allocations Table (Specific vendor selections from LP)
CREATE TABLE optimization_allocations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    optimization_result_id INT NOT NULL,
    vendor_id INT NOT NULL,
    allocated_cost DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (optimization_result_id) REFERENCES optimization_results(id) ON DELETE CASCADE,
    FOREIGN KEY (vendor_id) REFERENCES vendors(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 3. Seed Data Generation Strategy

To create a realistic, high-fidelity testing dataset of 150 events (50 Weddings, 50 Birthdays, 50 Funerals), we define mathematical relationships modeling fixed overheads, volume discounts, step-wise capacity scaling, and location factors.

### A. Mathematical Modeling of Category Costs

Costs are calculated programmatically using the following equations rather than linear scaling:

$$Cost = \left( FixedBase + ScalingComponent + StepComponent \right) \times LocationFactor \times (1 + \epsilon)$$

Where:
* **$LocationFactor$**: Uniformly randomized index $\in [0.8, 1.8]$ representing regional price variation (e.g. Metro vs. Rural).
* **$\epsilon$**: Random variation (noise) $\sim \text{Uniform}(-0.10, +0.15)$ representing custom preferences, surcharges, or negotiation.

#### Category Scaling Rules

1. **Event Centers (Venue)**
   * *Stepped pricing based on capacity tier.*
   * **Formula**: 
     $$FixedBase = \begin{cases} 2500 & \text{if } guest\_count \le 150 \\ 6000 & \text{if } 150 < guest\_count \le 500 \\ 12000 & \text{if } guest\_count > 500 \end{cases}$$
     *(No guest-level variable component).*

2. **Caterers**
   * *Strong per-guest component with log volume discount scaling.*
   * **Formula**:
     $$FixedBase = 800$$
     $$ScalingComponent = guest\_count \times CostPerGuest \times \left(1 - 0.05 \times \ln(guest\_count / 50)\right)$$
     * $CostPerGuest$ defaults by Event Type: Wedding ($35), Funeral ($25), Birthday ($20).

3. **Drink Suppliers**
   * *Per-guest variable cost.*
   * **Formula**: 
     $$ScalingComponent = guest\_count \times CostPerGuest$$
     * $CostPerGuest$: Wedding ($15), Funeral ($10), Birthday ($8).

4. **Security & Ushers**
   * *Discrete headcount staffing.*
   * **Formula**:
     $$StepComponent = \lfloor guest\_count / 75 \rfloor \times StaffDayRate$$
     * Security Day Rate: $200. Ushers Day Rate: $120.

5. **DJs, MCs, Light Engineers**
   * *Primarily fixed baseline, independent of guest count.*
   * **Formula**:
     $$FixedBase = BaseRate$$
     * $BaseRate$ defaults by Event Type:
       * DJs: Wedding ($1000), Birthday ($600), Funeral ($400).
       * MCs: Wedding ($1200), Birthday ($500), Funeral ($300).
       * Light Engineers: Wedding ($800), Birthday ($400), Funeral ($200).

6. **Decorators**
   * *Fixed base with sub-linear layout scaling.*
   * **Formula**:
     $$FixedBase = BaseRate$$
     $$ScalingComponent = 15 \times (guest\_count)^{0.7}$$
     * $BaseRate$: Wedding ($3000), Birthday ($1000), Funeral ($800).

---

### B. Logical Event Profiles (150 Total Events)

| Event Type | Count | Target Guest Count Range | Average Cost | Main Cost Driver |
| :--- | :--- | :--- | :--- | :--- |
| **Wedding** | 50 | 100 - 800 | $25,000 - $60,000 | Event Center & Decorators (High fixed) |
| **Birthday** | 50 | 50 - 300 | $5,000 - $18,000 | Caterers & DJs (Scale-driven) |
| **Funeral** | 50 | 150 - 1000 | $8,000 - $30,000 | Event Center & Caterers (Capacity-driven) |

---

### C. Execution Pipeline for Seeding

1. **Populate Users & Vendors**:
   * Seed 2 users (1 Planner, 1 Admin).
   * Seed 45 vendors (5 vendors per category for all 9 categories, with rating_score and reliability_score distributed across a realistic quality spectrum: 2.5 to 4.9).
2. **Generate Events Loop (1 to 150)**:
   * Instantiate an Event (assign random date, assign guest_count, assign location_factor).
   * Loop through all 9 vendor categories and calculate estimated costs using the mathematical models.
   * Select a vendor from the catalog for each category.
   * Calculate actual cost by adding simulated vendor-specific deviations (e.g. Vendor A averages +5% cost overestimation; Vendor B averages -2%).
   * Insert records into `events`, `historical_cost_data`, and `vendor_ratings` tables.
