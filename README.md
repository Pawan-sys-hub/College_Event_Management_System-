# CEMS – College Event Management System

BCA 6th semester, Project II (Tribhuvan University).

A web app where students find college events, register, get a QR ticket, check in at the
door and download a certificate. Organizers run their events and scan tickets; admins manage
everything and see attendance reports.

Built with **Flask** (app factory + blueprints), **MySQL** (SQLAlchemy + Flask-Migrate),
**Flask-Login**, **Flask-WTF**, **qrcode**, **ReportLab**, Bootstrap 5, Chart.js and html5-qrcode.

---

## Features

**Visitors**
- Home page with upcoming events; events list with search (`title LIKE`), filters (category, department, date) and pagination
- Event page: details, seats-left ring, waitlist count, "Add to calendar" (.ics)
- Register an account (students only)

**Students**
- Register for an event in one click → QR ticket (or a place on the **FIFO waitlist** when full)
- Blocked if the event **clashes in time** with one they already have, or the deadline has passed
- Cancel → the first person on the waitlist gets the seat automatically
- Dashboard: next event, **"For you" recommendations** (cosine similarity, % match),
  events attended chart, attendance ring
- My tickets (Upcoming / Waitlisted / Checked in / Missed), ticket page with QR + Save as PDF
- Certificates: PDF for every completed event they attended (unique certificate number)
- Profile with interests (used by the recommendations)

**Organizers** (own events only)
- Create / edit / delete events with validation and banner upload
- Participants list that updates live as people check in
- Scan page: phone camera (html5-qrcode) or typed registration ID → check-in via `POST /api/scan`

**Admins**
- Dashboard: registrations, events, waitlist, certificates, average attendance, registrations chart, waitlist queue
- Manage all events (search, filters, pagination, edit, delete with confirmation)
- Users: search, filter by role, change a user's role
- Attendance & reports: per-event registered / attended / %, bar chart, **CSV export**, print

---

## Setup (first time)

You need Python 3.10+ and MySQL 8 (or MariaDB / XAMPP) running on `localhost:3306`.

**1. Database and user** (in `sudo mysql`, or phpMyAdmin → SQL):
```sql
CREATE DATABASE cems_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'pawan'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON cems_db.* TO 'pawan'@'localhost';
FLUSH PRIVILEGES;
```

**2. Python packages**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**3. Settings** — copy the example and fill in your values (this file is never committed):
```bash
cp .env.example .env
```
`SECRET_KEY` can be any long random text (`python -c "import secrets; print(secrets.token_hex(32))"`).
Special characters in `DB_PASSWORD` (like `@` or `!`) are fine: `config.py` encodes them with `quote_plus`.

**4. Tables and test data**
```bash
flask --app run check-db        # must print: OK: connected to database 'cems_db'
flask --app run db upgrade      # creates / updates the tables from migrations/
flask --app run create-admin    # first admin, from ADMIN_NAME / ADMIN_EMAIL / ADMIN_PASSWORD in .env
python seed.py                  # optional demo data (uses ADMIN_* and SEED_DEMO_PASSWORD from .env)
```
(First time only, if there is no `migrations/` folder yet: `flask --app run db init` and
`flask --app run db migrate -m "initial tables"` before `db upgrade`.)

## Run

```bash
source venv/bin/activate
python run.py                   # http://127.0.0.1:5000/
```

Start again with fresh test data: `python seed.py --reset`.
After changing `app/models.py`: `flask --app run db migrate -m "what changed"` then `flask --app run db upgrade`.

## Test accounts (from `seed.py` — development only)

No passwords are written in the code or in this README: they come from your `.env`.

| Role | Email | Password |
|---|---|---|
| Admin | the `ADMIN_EMAIL` in your `.env` | `ADMIN_PASSWORD` in `.env` |
| Organizer | prakash@college.edu.np, anjali@college.edu.np | `SEED_DEMO_PASSWORD` in `.env` |
| Student | sita@college.edu.np (also aarav@, kriti@, rohan@, nisha@, ujjwal@, binita@, sagar@, pooja@, dipesh@ – all @college.edu.np) | `SEED_DEMO_PASSWORD` in `.env` |

**Demo walkthrough**
1. **Waitlist:** *Python Bootcamp* is full (8 seats). Log in as `dipesh@` → event page shows "You're number 1 on the waitlist".
2. **Promotion:** log in as `sita@` → My tickets → Python Bootcamp → *Cancel registration*. Log in as `dipesh@` again → he now has a QR ticket.
3. **Check-in:** log in as `prakash@` → Scan → *Tech Fest 2026* → press a demo code (or type `CEMS-00008`). Open *Participants* in another tab: it updates within 10 seconds.
4. **Certificate:** `sita@` attended the *UI/UX Design Workshop* → Certificates → Download PDF.
5. **Reports:** `admin@` → Attendance & reports → Export CSV.

## Tests

```bash
pytest -q          # 89 tests, about 40 seconds
```
Tests use a temporary in-memory SQLite database and temporary folders, so they never touch MySQL or your files.

| File | What it checks |
|---|---|
| `tests/test_algorithms.py` | the 5 algorithms, including hand-calculated cosine examples |
| `tests/test_auth.py` | register, login, remember me, logout; **every route refuses visitors and wrong roles** |
| `tests/test_events.py` | lists, search, filters, pagination, create / edit / delete, validation, banner uploads, organizer ownership |
| `tests/test_registration.py` | duplicates, full → waitlist, cancel promotes FIFO, time clash, deadline, "For you" |
| `tests/test_scan_api.py` | `/api/scan` results, permissions, CSRF header, live attendance |
| `tests/test_reports_certificates.py` | certificates + PDF, role change, reports + CSV, chart APIs, 500 page |
| `tests/test_seeded_pages.py` | every page works with the seeded data, for every role |

---

## Algorithms (`app/services/algorithms.py`, written by hand)

1. **Cosine similarity – "For you".** The student and each event become vectors with one number per
   category (+1 position for "event is for my department"). Student: 1 for each interest + 1 for every
   attended event in that category. Event: 1 for its category.
   `cos(u, e) = (u · e) / (|u| × |e|)`; the top events by score are shown as "% match".
   *Example:* u = [1,0,1,1], e = [1,0,0,1] → 2 / (√3 × √2) = 0.816 → **82 % match**.
2. **FIFO waitlist.** When an event is full, new registrations are `waitlisted`. When someone cancels,
   the waitlisted registration with the **oldest `created_at`** gets the seat (first in, first out).
3. **Time clash.** Two events overlap when `start1 < end2 and start2 < end1`
   (one ending at 12:00 and the next starting at 12:00 do **not** clash).
4. **Event status.** cancelled → `cancelled`; now < start → `upcoming`; start ≤ now < end → `ongoing`;
   otherwise `completed`.
5. **Attendance percentage.** `round(attended × 100 / registered)`, and 0 when nobody registered.

**No overbooking:** registration locks the event row with `SELECT … FOR UPDATE`
(`with_for_update()`), so two students can't both take the last seat. The check-in locks the
registration row the same way, so a ticket can't be checked in twice.

## Security

- Passwords hashed with Werkzeug (`generate_password_hash`); never stored or shown in plain text
- **CSRF** protection on every form (Flask-WTF `CSRFProtect`) and on the scan API (`X-CSRFToken` header)
- **Role check on every route** (`@role_required`, JSON 401/403 for the API) — a test walks all routes
- Organizers can only change and scan their own events; students only see their own tickets and certificates
- Secrets only in `.env` (git-ignored); `.env.example` shows the keys without values
- Uploads: JPG/PNG only, ≤ 2 MB, checked with Pillow that it really is an image, saved under a random name
- Certificates are not in `static/`: they are sent only to their owner
- Login redirect (`?next=`) only goes to pages of this site; same error for wrong email and wrong password
- Error pages for 403, 404, 413 (file too big) and 500 (no technical details shown)
- `python run.py` runs Flask's debug mode when `FLASK_ENV=development`: use it on your own computer only

---

## Pages

| URL | Who | Template (in `app/templates/`) |
|---|---|---|
| `/` | everyone | `public/home.html` |
| `/events`, `/events/<id>` | everyone | `public/events.html`, `public/event_detail.html` |
| `/events/<id>/calendar.ics` | everyone | (file made in `public/routes.py`) |
| `/login`, `/register`, `/logout` | everyone | `public/login.html`, `public/register.html` |
| `/profile` | logged in | `student/profile.html` |
| `/dashboard` | student (others are sent to their own home) | `student/dashboard.html` |
| `/events/<id>/register` (POST) | student | – |
| `/tickets`, `/tickets/<id>`, `/tickets/<id>/cancel` (POST) | student | `student/tickets.html`, `student/ticket.html` |
| `/certificates`, `/certificates/<id>/download` | student | `student/certificates.html` |
| `/organizer/events`, `/organizer/events/new`, `/organizer/events/<id>/edit`, `…/delete` (POST) | organizer | `organizer/events.html`, `admin/event_form.html` |
| `/organizer/events/<id>/participants` | organizer | `organizer/participants.html` |
| `/organizer/scan` | organizer | `organizer/scan.html` |
| `/admin` | admin | `admin/dashboard.html` |
| `/admin/events`, `/admin/events/new`, `/admin/events/<id>/edit`, `…/delete` (POST) | admin | `admin/events.html`, `admin/event_form.html` |
| `/admin/users`, `/admin/users/<id>/role` (POST) | admin | `admin/users.html` |
| `/admin/reports`, `/admin/reports.csv` | admin | `admin/reports.html` |
| `/api/scan` (POST), `/api/events/<id>/attendance` | organizer, admin | JSON |
| `/api/student/activity` | student | JSON (dashboard chart) |
| `/api/admin/trend`, `/api/admin/attendance` | admin | JSON (charts) |
| `/style-guide` | everyone | `style_guide.html` (design check page) |

## Project structure

```
College_Event_Management_System/
├── run.py                 start the app
├── config.py              settings, read from .env
├── seed.py                test data
├── requirements.txt       Python packages
├── .env / .env.example    secrets (not in git) / the keys you need
├── migrations/            database migrations (Flask-Migrate / Alembic)
├── tests/                 pytest tests
└── app/
    ├── __init__.py        create_app(): extensions, blueprints, error pages, check-db command
    ├── extensions.py      db, migrate, login_manager, csrf
    ├── models.py          tables: User, Category, Event, Registration, Certificate
    ├── forms.py           LoginForm, RegisterForm, EventForm
    ├── decorators.py      role_required
    ├── constants.py       fixed lists (sidebar items, departments, icons, limits)
    ├── template_helpers.py date filters, sidebar for the logged-in role, page_url()
    ├── blueprints/        public · auth · student · organizer · admin · api  (routes.py each)
    ├── services/          algorithms · registration · events · qr · certificates · stats
    ├── templates/         base.html, layouts/, partials/, one folder per area, errors/
    └── static/            css/cems.css, js/ (main, charts, dashboard, scan), img/
```

**How one request works:** a URL calls a route function in `app/blueprints/<area>/routes.py`.
It checks the role, uses a service (e.g. `register_for_event`) and the models to read or change the
database, then calls `render_template()`. The template extends a layout, which extends `base.html`;
repeated pieces come from `partials/macros.html`.
