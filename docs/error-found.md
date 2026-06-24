# EventSense — Errors Found (Backend & Frontend-Backend Connection)

> **Audit Date:** 2026-06-23  
> **Scope:** Backend Python code (`app/`, `eventsense_dss/`) and Frontend HTML/JS (`app/*.html`, `app/js/`)

---

## CRITICAL — Backend Errors

### E1. `auth.py:60` — PyJWT exception class may not catch properly
- **File:** `app/auth.py:60`
- **Issue:** `except jwt.PyJWTError` — In newer versions of the `pyjwt` library, the exception class may be `jwt.exceptions.PyJWTError` or `jwt.InvalidTokenError`. If the import resolution fails, token validation errors will not be caught, causing a 500 error instead of a proper 401.
- **Fix:** Use `except jwt.PyJWTError` or catch both `jwt.PyJWTError` and `Exception`.

### E2. `vendor.py:13` — Fragile vendor matching falls back to hardcoded ID 1
- **File:** `app/routes/vendor.py:13`
- **Issue:** `Vendor.name.like(f"%{current_user.username}%") | (Vendor.id == 1)` — The fallback to `Vendor.id == 1` will always match the first vendor in the database, returning incorrect data for any vendor user whose name doesn't match a vendor name.
- **Fix:** Remove the `| (Vendor.id == 1)` fallback and raise a proper 404.

### E3. `config.py:5` — Hardcoded absolute SQLite path (non-portable)
- **File:** `eventsense_dss/config.py:5`
- **Issue:** `DATABASE_URL = "sqlite:///C:/Users/USER/Videos/EventSense/eventsense.db"` — The absolute path hardcodes this specific machine. The project will break if cloned elsewhere or deployed.
- **Fix:** Use a relative path: `sqlite:///./eventsense.db`.

### E4. `run_server.py:6` — `reload=True` used (development-only flag)
- **File:** `run_server.py:6`
- **Issue:** `uvicorn.run(..., reload=True)` — This is for development only. In production it can cause double-loading and instability.
- **Fix:** Use an environment variable or separate run configs.

### E5. `signin` endpoint expects `username` but frontend labels it "Email Address"
- **File:** `app/Sign-in.html:224` sends `formData.append('username', email)`.
- **Issue:** The label says "Email Address" so users will enter their email, but the backend `public.py:57` queries `User.username == form_data.username`. If the system uses separate username/email fields, users will never be able to log in with their email.
- **Fix:** Either rename the label to "Username" or change the backend to also query by email.

### E6. `requirements.txt:3` — Inconsistent pyjwt package name
- **File:** `requirements.txt:3`
- **Issue:** Uses `pyjwt[crypto]` but the code imports `jwt`. The PyPI package is `PyJWT`, not `pyjwt`. This can cause `ModuleNotFoundError`.
- **Fix:** Change to `PyJWT[crypto]>=2.7.0`.

---

## HIGH — Backend Logic Errors

### E7. `analytics.py:74-76` — Incorrect savings calculation mixing optimization estimates with actual costs
- **File:** `eventsense_dss/analytics.py:74-76`
- **Issue:** `get_optimization_savings_summary` compares `OptimizationResult.total_estimated_cost` against `HistoricalCostData.actual_cost` for the same `event_id`. But the optimization may have selected different vendors than those actually used, so the comparison is invalid.
- **Fix:** Compare `OptimizationResult.optimized_value` vs `OptimizationResult.total_estimated_cost` instead.

### E8. `optimizer.py:92` — MILP may be extremely slow with 100+ binary variables
- **File:** `eventsense_dss/optimizer.py:92`
- **Issue:** All 100+ vendor variables are declared as binary integers (`integrality = np.ones(n_variables)`). `scipy.optimize.milp` solving a pure integer linear program with 100+ binary variables is computationally expensive and may time out.
- **Fix:** Use a heuristic or reduce the problem size per category.

### E9. `seed.py:170-171` — `actual_cost` initialized as `0.0` instead of `None`
- **File:** `eventsense_dss/seed.py:170-171`
- **Issue:** `actual_cost=0.0` — The model defines `actual_cost` as `nullable=True`, but the seed forces it to `0.0` temporarily before overwriting it. This makes it impossible to distinguish "no data" from "cost was zero."
- **Fix:** Initialize as `None`.

---

## HIGH — Frontend-Backend Connection Errors

### E10. **All dashboard pages display hardcoded static data instead of fetching from APIs**
- **Files:** `Dashboard.html`, `Event-list.html`, `Client-Dashboard.html`, `Vendor-Dashboard.html`, `Vendor-detail.html`, `Vendor-list.html`
- **Issue:** Every dashboard page shows hardcoded static HTML data (e.g., "24 Active Events", "₦145,500,000 Total Budget"). There is zero JavaScript making `fetch()` calls to the backend endpoints (`/events`, `/vendors`, `/client/events`, `/planner/analytics-summary`, etc.).
- **Impact:** Users see fake/mock data even when the backend is running correctly. The frontend and backend are completely disconnected for all authenticated views.

### E11. `Create-event.html` — Form does not submit data to backend
- **File:** `app/Create-event.html`
- **Issue:** The form has no JavaScript `fetch()` or `form action`. Submitting the form does nothing — the event is never actually created in the database.
- **Fix:** Add a form submit handler that POSTs to `/events`.

### E12. `Event-detail&optimization.html:454-484` — "Run Optimization" button is purely cosmetic
- **File:** `app/Event-detail&optimization.html`
- **Issue:** The `runOptimization()` function uses `setTimeout()` to reveal pre-rendered HTML. It never calls the `/optimize` or `/planner/optimize` API endpoint. The optimization results are completely faked.
- **Fix:** Make the function POST to `/planner/optimize` with real parameters and render the response.

### E13. `auth-guard.js` — No token validation, just existence check
- **File:** `app/js/auth-guard.js`
- **Issue:** Only checks `if (!localStorage.getItem('access_token'))` — does not verify token expiry, signature, or validity against the backend. A stale or forged token will pass.
- **Fix:** Add a `/api/status` or `/users/me` validation call.

---

## MEDIUM — Duplication & Design Issues

### E14. **Duplicated endpoints between `main.py` root routes and `planner.py` prefixed routes**
- **Files:** `app/main.py:58-108` vs `app/routes/planner.py:34-107`
- **Issue:** Both files define `/estimate`, `/optimize`, `/analytics/{event_id}`, `/events`, and `/events/{event_id}` with identical logic. This leads to route conflicts and confusion about which is canonical.
- **Fix:** Remove root-level duplicates and keep only the prefixed planner routes.

### E15. `Client-Dashboard.html` and `Vendor-Dashboard.html` — No role-appropriate API data
- **Issue:** These dashboards show static HTML unrelated to the logged-in user's actual data. No attempt is made to fetch from `/client/events` or `/vendor/profile` or `/vendor/allocations`.

---

## LOW — Minor Issues

### E16. `Sign-Up.html:251` — Sends full name as `username`
- **File:** `app/Sign-Up.html:241,254`
- **Issue:** The "FULL NAME" field value is sent as `username` in the JSON body. This conflates display name with login credential.
- **Fix:** Add a separate `username` field or use email as username.

### E17. `Insight-Moments.html:95` — Typo in Tailwind config
- **File:** `app/Insight-Moments.html:95`
- **Issue:** `"lineHeight": "400px"` for `headline-md` — should be `"40px"`. This will make all headline-md text have 400px line height (broken rendering).

### E18. `Homepage.html` — All navigation links point to Sign-in.html
- **File:** `app/Homepage.html:131-134`
- **Issue:** The navbar links for Dashboard, Events, Vendors all point to `Sign-in.html` instead of their respective pages. This is a placeholder approach but gives a broken navigation UX.

### E19. `auth-flow-readme.md` — Present but not reviewed
- **File:** `app/auth-flow-readme.md`
- **Likely outdated or incomplete documentation.**

---

## SUMMARY TABLE

| # | Severity | Area | Description |
|---|----------|------|-------------|
| E1 | CRITICAL | `auth.py:60` | PyJWT exception not caught properly |
| E2 | CRITICAL | `vendor.py:13` | Fragile vendor fallback to ID=1 |
| E3 | CRITICAL | `config.py:5` | Hardcoded absolute DB path |
| E4 | CRITICAL | `run_server.py:6` | `reload=True` in production |
| E5 | CRITICAL | `Sign-in.html` / `public.py` | Email field ≠ username field mismatch |
| E6 | CRITICAL | `requirements.txt:3` | Wrong package name `pyjwt` vs `PyJWT` |
| E7 | HIGH | `analytics.py:74-76` | Incorrect savings calculation logic |
| E8 | HIGH | `optimizer.py:92` | MILP too slow with 100+ binary vars |
| E9 | HIGH | `seed.py:170-171` | `actual_cost` initialized as 0 not None |
| E10 | HIGH | All dashboards | Static hardcoded data, no API calls |
| E11 | HIGH | `Create-event.html` | Form submits nowhere |
| E12 | HIGH | `Event-detail&optimization.html` | "Optimize" button fakes results |
| E13 | HIGH | `auth-guard.js` | No token validation |
| E14 | MEDIUM | `main.py` / `planner.py` | Duplicated route definitions |
| E15 | MEDIUM | Client/Vendor dashboards | No role-specific API data |
| E16 | LOW | `Sign-Up.html:254` | Full name sent as username |
| E17 | LOW | `Insight-Moments.html:95` | Typo: 400px line height |
| E18 | LOW | `Homepage.html:131-134` | All nav links point to sign-in |
| E19 | LOW | `auth-flow-readme.md` | Documentation |
