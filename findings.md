# Optimizer Investigation — Location Factor & Budget Findings

## 1. Exact Request and Response

**Request** (`POST /planner/optimize`):
```json
{
  "budget": 500000,
  "guest_count": 500,
  "location_factor": 1.5,
  "min_score_threshold": 0.0
}
```

**Response:**
```json
{
  "status": "Optimal",
  "selected_vendors": [
    { "category": "Decorators",     "cost": 5410.17,  "score": 86.05 },
    { "category": "DJs",            "cost": 1888.36,  "score": 84.72 },
    { "category": "Caterers",       "cost": 7821.77,  "score": 85.92 },
    { "category": "MCs",            "cost": 1187.35,  "score": 87.63 },
    { "category": "Security",       "cost": 1267.85,  "score": 86.89 },
    { "category": "Ushers",         "cost": 694.30,   "score": 85.39 },
    { "category": "Light Engineers","cost": 1120.27,  "score": 84.31 },
    { "category": "Drink Suppliers","cost": 3813.61,  "score": 86.75 },
    { "category": "Event Centers",  "cost": 10313.86, "score": 81.46 }
  ],
  "total_optimized_cost": 33517.54,
  "average_vendor_score": 85.46,
  "optimization_savings": 466482.46
}
```

---

## 2. Budget Flow Through the MILP Formulation

The budget constraint in `eventsense_dss/optimizer.py` uses the raw, unmodified `budget` value. Here is exactly how it flows:

| Step | Code (line) | What happens |
|---|---|---|
| 1. Build vendor-cost vector | `c = np.array([v["cost"] ...])` (59) | Each eligible vendor's computed cost becomes a coefficient |
| 2. Build inequality matrix | `A_ub = c.copy().reshape(1, -1)` (70) | The cost vector itself becomes the constraint row |
| 3. Set lower bound | `constraint_lb = np.array([... 0.0])` (79) | Budget constraint lower bound = 0 |
| 4. Set upper bound | `constraint_ub = np.array([... float(budget)])` (81) | Budget constraint upper bound = **500000.0** (raw, unscaled) |
| 5. Create constraint | `LinearConstraint(A_combined, lb, ub)` (83) | Enforces: `0 ≤ Σ(cost_i × x_i) ≤ 500000` |
| 6. Solve | `milp(c=c, ...)` (92) | Minimizes total cost subject to the bounds above |

**No division, scaling, or substitution of the budget value occurs anywhere in the pipeline.** The full 500000 is passed directly as the upper bound. The solver's feasible region includes any 9-vendor bundle whose total cost lies anywhere between ₦0 and ₦500,000.

---

## 3. Vendor Cost Ranges in the Seeded Data

Per-vendor cost fed to the solver = `base_cost × guest_count_scale × location_factor` where:

```
guest_count_scale = sqrt(500 / 100) ≈ 2.2361
location_factor   = 1.5
combined_multiplier = 2.2361 × 1.5 ≈ 3.3541
```

| Category | Vendors | Base cost range | After scale (3.3541×) |
|---|---|---|---|
| Decorators | 12 | ₦1,613 – ₦4,359 | ₦5,410 – ₦14,621 |
| DJs | 10 | ₦563 – ₦1,153 | ₦1,888 – ₦3,867 |
| Caterers | 15 | ₦2,332 – ₦4,909 | ₦7,822 – ₦16,465 |
| MCs | 10 | ₦354 – ₦1,166 | ₦1,187 – ₦3,911 |
| Security | 10 | ₦378 – ₦788 | ₦1,268 – ₦2,643 |
| Ushers | 10 | ₦207 – ₦535 | ₦694 – ₦1,794 |
| Light Engineers | 10 | ₦334 – ₦979 | ₦1,120 – ₦3,284 |
| Drink Suppliers | 10 | ₦1,137 – ₦2,609 | ₦3,814 – ₦8,751 |
| Event Centers | 15 | ₦3,075 – ₦14,940 | ₦10,314 – ₦50,110 |

**Even picking the most expensive vendor in every category yields only ~₦105,446** — still well under the ₦500,000 budget. The ₦33,517 result is the solver correctly picking the cheapest vendor in each category.

---

## 4. Objective Function — Minimization, Not Budget Targeting

The solver's objective (line 59) is:

```python
c = np.array([v["cost"] for v in eligible_vendors], dtype=float)
res = milp(c=c, ..., constraints=constraints)   # minimizes c^T x
```

**This is a pure cost-minimization MILP.** Its sole goal is to pick the cheapest available vendor per category, subject to the budget being an upper ceiling. Since every individual vendor cost is tiny relative to the budget, the inequality constraint never binds — the solver selects the absolute cheapest vendor in every category and terminates.

The "optimization_savings" of ₦466,482 is calculated as `budget − total_optimized_cost`. It represents **headroom** (how much of the budget went unused), not actual savings from vendor optimization.

**This is correct, expected behavior for a cost-minimization solver.** The low total is not a bug; it is the algorithm working exactly as designed. If the intended behavior were to spend closer to the budget (e.g., maximize vendor quality scores while staying within budget), the objective function would need to be changed to something like score maximization with a minimum-spend floor — but that is a product decision, not a code defect.

---

## Summary

| Question | Finding |
|---|---|
| Does budget get divided/scaled/substituted? | **No.** Full `500000` flows directly to the MILP upper bound. |
| Are vendor costs tiny relative to budget? | **Yes.** Maximum possible total across all 9 categories is ~₦105K; minimum is ~₦34K. |
| Is the low result correct? | **Yes.** The solver minimizes cost. With cheap vendors and no floor constraint, it picks the cheapest. |
| What would need to change to spend closer to budget? | Change the objective to maximize score (not minimize cost) within the budget, or add a minimum-spend constraint. |
