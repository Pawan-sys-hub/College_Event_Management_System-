# CEMS – College Event Management System (BCA Project II)

## Current phase: BACKEND + DATABASE
The frontend (Jinja templates, CSS, JS) is done. Keep all existing templates and design;
replace mock data (`app/mock_data.py`) with real database data, step by step.

## Stack
Flask (app factory + blueprints), Flask-SQLAlchemy, Flask-Migrate, PyMySQL, Flask-Login,
Flask-WTF (forms + CSRF), python-dotenv, qrcode, ReportLab, pytest. Database: MySQL, `cems_db`.

## Secrets
- All credentials are in `.env` (never commit it, never print its values, never hard-code them).
  `config.py` reads them with python-dotenv.
- The DB password has special characters: the SQLAlchemy URL is built with `quote_plus(password)`.

## Structure
```
run.py  config.py  seed.py  migrations/  tests/
app/__init__.py (create_app)  extensions.py  models.py  decorators.py  forms.py
app/services/algorithms.py, qr.py, certificates.py, stats.py
app/blueprints/{public,auth,student,organizer,admin,api}/routes.py
app/templates/  app/static/
```

## Tables
users, categories, events, registrations (UNIQUE user+event, status registered/waitlisted/cancelled),
certificates. Foreign keys; indexes on events.start_at and registrations.status.

## Algorithms (hand-written in app/services/algorithms.py, no sklearn), each with pseudocode
docstring + pytest tests: cosine_similarity + recommend_events, FIFO waitlist promotion,
has_time_clash (start1 < end2 and start2 < end1), event_status, attendance_percentage.

## Rules
- Passwords hashed with werkzeug.security.
- Registration runs in a transaction with `with_for_update()` on the event row (no overbooking).
- Check role permissions on every protected route (`role_required`).
- Keep code simple and commented: the student must explain it in the viva.
- One step at a time; after each step say what to run and what to test.
- Run things in the project venv (`venv/bin/python`), never system pip.
