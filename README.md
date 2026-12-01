# CEMS – College Event Management System

BCA 6th semester, Project II (Tribhuvan University).
**Backend phase in progress.** Done: app factory, blueprints, MySQL models, login and roles,
event pages, registration with waitlist, QR tickets and check-in, "For you" recommendations.
Still on `app/mock_data.py`: student certificates, admin dashboard / users / reports.

## Run it

```bash
python3 -m venv venv                       # first time only
source venv/bin/activate
pip install -r requirements.txt            # first time only
cp .env.example .env                       # first time only, then put your own values in .env
flask --app run check-db                   # test the MySQL connection
flask --app run db upgrade                 # create / update the tables
python seed.py                             # test data (python seed.py --reset to start again)
python run.py                              # http://127.0.0.1:5000/
```

Test accounts from `seed.py` (development only):

| Role | Email | Password |
|---|---|---|
| Admin | admin@college.edu.np | Admin@123 |
| Organizer | prakash@college.edu.np, anjali@college.edu.np | Organizer@123 |
| Student | sita@college.edu.np (also aarav@, kriti@, rohan@, nisha@, ujjwal@, binita@, sagar@, pooja@, dipesh@) | Student@123 |

Run the tests (they use a temporary SQLite database, not MySQL): `pytest -q`

Demo data from `seed.py`: **Python Bootcamp** is full (8 seats) with Dipesh #1 and Pooja #2 on the
waitlist. Log in as sita@ → cancel her Bootcamp ticket → log in as dipesh@: he now has a ticket.
Sita attended the UI/UX workshop on 1 Dec (shows on her dashboard).

After changing `app/models.py`: `flask --app run db migrate -m "what changed"` then `flask --app run db upgrade`.

## Pages

| URL | What it is | Template (in `app/templates/`) |
|---|---|---|
| `/` | Home: hero, search, categories, upcoming events | `public/home.html` |
| `/events` | All events with search and filters | `public/events.html` |
| `/events/<id>` | One event: details, seats ring, Register | `public/event_detail.html` |
| `/events/<id>/calendar.ics` | "Add to calendar" file | (made in `public/routes.py`) |
| `/login` | Log in | `public/login.html` |
| `/register` | Create account | `public/register.html` |
| `/dashboard` | Student dashboard (sends organizers/admins to their own home) | `student/dashboard.html` |
| `/tickets` | My tickets | `student/tickets.html` |
| `/tickets/<id>` | One ticket with QR, Save as PDF | `student/ticket.html` |
| `/certificates` | My certificates | `student/certificates.html` |
| `/profile` | Profile and interests (all roles) | `student/profile.html` |
| `/organizer/events` | Organizer: my events | `organizer/events.html` |
| `/organizer/events/<id>/participants` | Organizer: participant list | `organizer/participants.html` |
| `/organizer/scan` | Organizer: scan tickets at the door | `organizer/scan.html` |
| `/admin` | Admin dashboard | `admin/dashboard.html` |
| `/admin/events` | Admin: manage events | `admin/events.html` |
| `/admin/events/new`, `/admin/events/<id>/edit` | Admin: event form | `admin/event_form.html` |
| `/admin/users` | Admin: users and roles | `admin/users.html` |
| `/admin/reports` | Admin: attendance and reports | `admin/reports.html` |
| `/style-guide` | Design system check page | `style_guide.html` |
| any unknown URL | Not found page | `errors/404.html` |

## Folders

```
College_Event_Management_System/
├── run.py              Start here: creates the app and runs it
├── config.py           Settings, read from .env (passwords never in the code)
├── .env                Your secrets (NOT in git). .env.example shows the keys
├── requirements.txt    Python packages
├── app/
│   ├── __init__.py     create_app(): builds the app, connects extensions, adds blueprints
│   ├── extensions.py   db, migrate, login_manager, csrf (created once, shared)
│   ├── models.py       Database tables: User, Category, Event, Registration, Certificate
│   ├── forms.py        Flask-WTF forms: login, register, event (server-side checks)
│   ├── decorators.py   role_required("admin") etc.
│   ├── constants.py    Fixed lists: sidebar items, departments, category icons
│   ├── mock_data.py    TEMPORARY sample data, removed step by step
│   ├── template_helpers.py  date filters, sidebar for the logged-in role, page_url()
│   ├── blueprints/     Routes, grouped by who uses them:
│   │   ├── public/     home, events, event detail, style guide
│   │   ├── auth/       log in, register, profile
│   │   ├── student/    dashboard, tickets, certificates   (URLs: /dashboard, /tickets ...)
│   │   ├── organizer/  my events, participants, scan      (URLs: /organizer/...)
│   │   ├── admin/      dashboard, events, users, reports  (URLs: /admin/...)
│   │   └── api/        JSON for JavaScript: POST /api/scan, live attendance (URLs: /api/...)
│   ├── services/       algorithms.py   hand-written algorithms (cosine similarity, FIFO waitlist, clash, status, %)
│   │                   events.py       event save/delete, banner upload
│   │                   registration.py register (row lock) / cancel / promote from waitlist
│   │                   qr.py           QR tokens and images (static/qr/)
│   │                   stats.py        dashboard numbers, chart data, recommendations
│   ├── templates/      HTML pages (Jinja2): base.html, layouts/, partials/, one folder per role
│   └── static/         css/cems.css, js/, img/
├── migrations/         Database migrations (created by flask db init)
├── seed.py             Test data
└── tests/              pytest tests (run: pytest -q)
```

How a page is built: a route function in `app/blueprints/<name>/routes.py` gets the data and calls `render_template()`. The page template **extends** a layout, the layout extends `base.html`, and repeated pieces come from `partials/macros.html`. In templates, links use the blueprint name: `url_for('public.events')`, `url_for('admin.users')`.

## Next phase (backend)

Replace `app/mock_data.py` with SQLAlchemy models, add Flask-Login for real login and roles, generate real QR codes and certificate PDFs, and make the forms save to the database.
