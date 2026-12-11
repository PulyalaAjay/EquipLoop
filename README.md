# EquipLoop — Smart Skill & Tool Lending Platform

A pure **Django** full-stack neighborhood sharing economy platform (with **Django Templates + Django Forms + Session Auth** for the web interface, plus **Django REST Framework** APIs ready for future ReactJS and AI/ML expansion).

## Architecture (`equiploop/backend/`)

- **`apps/accounts`**: Custom `User` model with `credit_balance`, `trust_score`, `neighborhood`, `completed_exchanges`, Django Admin integration, and JWT auth endpoints (`/api/auth/...`).
- **`apps/listings`**: `Category` & `Listing` models supporting physical **Tools** (per day + refundable deposit) and **Skill Sessions** (per hour), `JSONField` specifications, image uploads, filtering, and seed command (`seed_equiploop`).
- **`apps/bookings`**: Shared transactional service layer (`services.py`) powering both web views and DRF endpoints: state-machine (`requested → approved → checked_out → returned → completed` + `declined`/`cancelled`), `select_for_update()` overlap conflict checks, 6-character handoff code verification, atomic Time-Bank credit escrow & ledger (`CreditTransaction`), and neighbor trust-score `Review`s.
- **`apps/web`**: Pure Django full-stack web UI (`templates/` + `static/`) with the **Obsidian Atelier & Champagne Brass** luxury theme, dark/light toggle, Django Forms, CSRF-protected exchange actions, and native `<dialog>` verification modals.

## Running Locally (Single Django Command)

From `C:\Users\ajayt\OneDrive\Desktop\Pp\equiploop\backend`:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_equiploop
.\.venv\Scripts\python.exe manage.py runserver
```

- **Web App:** `http://127.0.0.1:8000/`
- **DRF Swagger API Docs:** `http://127.0.0.1:8000/api/docs/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`

### Demo Member Account
- **Email:** `demo@equiploop.io`
- **Password:** `EquipLoop@2026`
- Or click **Instant Demo: Arjun Mehta (18 CR)** on `/auth/`.
