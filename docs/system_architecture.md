# EventSense Decision Support System (DSS)
## System Architecture Design Document

This document outlines the high-level architecture, module boundaries, service separation plan, data flows, and dependency graph for the **EventSense** Decision Support System (DSS).

---

## 1. Full System Architecture Breakdown

EventSense is structured as a layered, service-oriented architecture designed to support core DSS functions: Cost Estimation, Budget Optimization (via Linear Programming), and Vendor Scoring.

```mermaid
graph TD
    UI[UI Layer: Dashboard & Optimizer Front-end] --> API[API Gateway / Service Layer]
    API --> Auth[Authentication & Authorization System]
    API --> Analytics[Analytics Engine]
    API --> LP[Linear Programming Optimization Engine]
    API --> Estimator[Budget Estimation Engine]
    
    LP --> VendorScore[Vendor Scoring Engine]
    Estimator --> HistData[Historical Data Access Layer]
    VendorScore --> HistData
    Analytics --> HistData
    
    HistData --> DB[(EventSense Relational Database)]
```

### Architectural Layers (in strict dependency/evaluation order)

1. **Historical Data Layer (Mandatory Seeded Dataset)**
   * **Purpose**: Provides the ground-truth foundation for estimation and scoring engines.
   * **Components**: Data Access Objects (DAOs), read-optimized repositories, and seeding routines for past events (Weddings, Birthdays, Funerals) across all 9 vendor categories.
   
2. **Database Schema (Logical Layer)**
   * **Purpose**: Logical storage models for historical events, vendor catalogs, performance logs, and optimization scenarios.
   * **Design**: Relational model enforcing referential integrity between event types, vendor contracts, ratings, and line-item actual costs.

3. **Budget Estimation Engine**
   * **Purpose**: Generates baseline cost estimates for event configurations based on historical data.
   * **Design**: Employs statistical estimation (e.g., confidence intervals, cost-per-guest metrics, regional coefficients) derived from historical Wedding, Birthday, and Funeral data.

4. **Linear Programming Optimization Engine**
   * **Purpose**: Formulates and solves optimization problems (e.g., maximizing vendor scores or minimizing cost within budget constraints).
   * **Design**: Maps user input constraints (total budget, mandatory categories) to canonical LP matrices, delegating to an LP solver.

5. **Vendor Scoring Engine**
   * **Purpose**: Computes multi-criteria performance scores for vendors.
   * **Design**: Evaluates historical performance logs using weighted criteria (cost deviation, rating history, reliability, and frequency of service).

6. **Analytics Engine**
   * **Purpose**: Generates high-level reports, variance analysis (estimated vs. actual costs), and portfolio performance trends.
   * **Design**: OLAP-style query engines extracting aggregations from historical data.

7. **Authentication & Authorization System**
   * **Purpose**: Enforces access control (RBAC) for planners, managers, and system administrators.
   * **Design**: Token-based security mechanism verifying permissions before invoking API operations.

8. **API Layer**
   * **Purpose**: Exposes DSS orchestrators, estimation services, and optimizer endpoints.
   * **Design**: RESTful resource paths and JSON payloads defining the integration contracts.

9. **UI Layer**
   * **Purpose**: Presentational views for decision-makers (optimization inputs, dashboards, reports).
   * **Design**: Client-side single-page architecture (defined in detail during the UI phase).

---

## 2. Module Boundaries

To ensure strict separation of concerns, the system is divided into clear logical modules:

| Module Name | Core Responsibilities | Inward Dependencies (Called By) | Outward Dependencies (Calls) |
| :--- | :--- | :--- | :--- |
| **`eventsense-core-data`** | Historical data seeding, entity definitions, persistence abstraction, read/write repositories. | `estimation`, `scoring`, `analytics`, `auth` | Database drivers |
| **`eventsense-estimation`** | Cost regression models, baseline generator for Event Types (Wedding, Birthday, Funeral). | `optimization`, `api` | `core-data` |
| **`eventsense-optimization`** | LP formulation, solver integration, budget allocation optimization. | `api` | `estimation`, `scoring` |
| **`eventsense-scoring`** | Quality index computation, category-specific vendor ranking (9 categories). | `optimization`, `analytics`, `api` | `core-data` |
| **`eventsense-analytics`** | Variance analysis, aggregations, trend generation. | `api` | `core-data` |
| **`eventsense-auth`** | Token validation, roles (Planner, Admin), session management. | `api` | `core-data` |
| **`eventsense-api`** | DTO mapping, validation, endpoint routing, execution orchestration. | `ui` | `auth`, `optimization`, `estimation`, `scoring`, `analytics` |

---

## 3. Data Flow Diagram

The following text-based flow diagram describes a typical budget optimization request:

```
[User UI]
   |
   | 1. Submit Optimization Request (Event Type, Total Budget, Constraints)
   v
[API Layer]
   |
   | 2. Authenticate & Authorize Request
   v
[Authentication System] (Success token verified)
   |
   | 3. Forward request parameters to Optimization Engine
   v
[LP Optimization Engine]
   |
   +---> 4. Request baseline estimations for Event Type
   |     v
   |   [Budget Estimation Engine]
   |     | Retrieve statistical ranges from Historical Data Layer
   |     v
   |   [Historical Data Layer] ---> (Return cost parameters)
   |
   +---> 5. Request vendor performance scores for the 9 categories
   |     v
   |   [Vendor Scoring Engine]
   |     | Aggregate rating logs and cost variances
   |     v
   |   [Historical Data Layer] ---> (Return vendor score list)
   |
   | 6. Formulate LP Matrix & Run Solver
   | 7. Generate optimal allocation plan
   v
[API Layer]
   |
   | 8. Format DSS Plan details & serialize response
   v
[User UI] (Render optimal vendor selection and cost breakdown)
```

---

## 4. Service Separation Plan

EventSense will be structured using a **Monolithic Modularity** pattern initially, transitioning to a **Service-Oriented Architecture (SOA)** as scaling demands dictate. 

### Logical Services
* **Estimation & Optimization Service (Compute-Intensive)**: Houses the LP Solver and the Estimation engine. Requires high CPU resources for solver iterations.
* **Vendor & Analytics Service (Data-Intensive)**: Processes log aggregations, scoring runs, and historical data queries.
* **Core API & Gateway Service (I/O-Intensive)**: Handles client routing, rate limiting, and session verification.

---

## 5. Dependency Graph

This graph illustrates the strict build-time and run-time dependencies of the system modules. Higher nodes depend on lower nodes.

```
       [ UI Layer ]
            │
            ▼
       [ API Layer ]
        /   │     \
       /    │      \
      ▼     ▼       ▼
 [ Auth ] [ Analytics ] [ LP Optimization Engine ]
    │        │            /              \
    │        │           ▼                ▼
    │        │   [ Budget Estimation ] [ Vendor Scoring ]
    │        │            \              /
    │        │             \            /
    ▼        ▼              ▼          ▼
   [       Historical Data Access Layer       ]
                        │
                        ▼
   [             Database Schema              ]
```

### Enforcement Rules:
1. **Down-only dependency**: Modules at a lower level in the graph must never import or call modules at a higher level (e.g., `eventsense-estimation` must have zero knowledge of `eventsense-api` or `eventsense-optimization`).
2. **Estimation & Scoring isolation**: The Estimation and Scoring modules are entirely decoupled from each other, allowing independent adjustment of scoring algorithms and estimation models.
