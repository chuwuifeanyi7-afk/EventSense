# EventSense — Auth Flow Wiring (MVP)

## Overview

Connected the 16 standalone Google Stitch HTML pages to the FastAPI backend's authentication endpoints. All 16 pages are served statically via a `StaticFiles` mount at `/`.

## Files Changed

| File | Change |
|---|---|
| `app/main.py:3,169-170` | Added `StaticFiles` import; mounted `app/` directory at `/` with `html=True`. API path operations take priority; unknown paths fall through to serve the HTML files. |
| `app/Sign-in.html` | Replaced placeholder form handler with `fetch('POST', '/signin')` using form-encoded body (`OAuth2PasswordRequestForm`). On success stores `access_token` + `role` in `localStorage`, redirects by role. On 401 shows inline error. |
| `app/Sign-Up.html` | Added `selectedRole` variable tracking the active role tab. Replaced `onsubmit` placeholder with `fetch('POST', '/signup')` sending JSON `{ username, email, password, role }`. On success redirects to `Sign-in.html`. |
| `app/js/auth-guard.js` | Created. Checks `localStorage.getItem('access_token')`, redirects to `Sign-in.html` if missing. |
| 8 protected HTML files | Added `<script src="js/auth-guard.js">` to `<head>` of Dashboard, Event-list, Event-detail&optimization, Create-event, Client-Dashboard, Vendor-Dashboard, Vendor-detail, Vendor-list. |

## Auth Flow

```
Sign-Up.html  ──POST /signup──>  (201) ──redirect──> Sign-in.html
Sign-in.html  ──POST /signin──>  (200) ──store token──> redirect by role:
                                planner  → Dashboard.html
                                client   → Client-Dashboard.html
                                vendor   → Vendor-Dashboard.html
                               (401) ──show inline error

Protected pages: on load, auth-guard.js checks localStorage.
No token → redirect to Sign-in.html. Token present → page loads.
```

## Endpoint Details

- **`POST /signup`** — accepts JSON `{ username, email, password, role }`. Returns `201` with `{ message, userId }`.
- **`POST /signin`** — accepts `application/x-www-form-urlencoded` (`username`, `password` per `OAuth2PasswordRequestForm`). Returns `{ access_token, token_type, role }`.

## Security Notes (MVP)

- Tokens are stored in `localStorage`, making them accessible to any JS on the same origin. **Production should use httpOnly cookies** (noted in comments in `Sign-in.html`).
- The auth guard is a presence check only — no role-based routing or token validation on the frontend yet. The backend enforces roles via `RoleChecker` on protected endpoints.
- The 8 marketing/public pages (Homepage, Sign-Up, Sign-in, Onboarding, Insight-Moments, Contact-Us, Value-proposition, Pricing) have no auth guard and remain publicly accessible.

## Files With Auth Guard (Protected)

- `Dashboard.html`
- `Event-list.html`
- `Event-detail&optimization.html`
- `Create-event.html`
- `Client-Dashboard.html`
- `Vendor-Dashboard.html`
- `Vendor-detail.html`
- `Vendor-list.html`

## Files Without Auth Guard (Public)

- `Homepage.html`
- `Sign-Up.html`
- `Sign-in.html`
- `Onboarding.html`
- `Insight-Moments.html`
- `Contact-Us.html`
- `Value-proposition.html`
- `Pricing.html`
