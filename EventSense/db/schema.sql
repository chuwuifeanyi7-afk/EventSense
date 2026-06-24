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
