# CEMS – College Event Management System

BCA 6th semester, Project II (Tribhuvan University).
**Backend phase in progress:** the app now uses an app factory and blueprints. Pages still read the mock data in `app/mock_data.py` until the database steps are done.

## Run it

```bash
python3 -m venv venv                 # first time only
source venv/bin/activate
pip install -r requirements.txt      # first time only
cp .env.example .env                 # first time only, then put your own values in .env
flask --app run check-db             # test the MySQL connection
python run.py
```

Open http://127.0.0.1:5000/. To see the other roles, add `?role=organizer` or `?role=admin`, or use the eye menu in the top bar. Pages under `/organizer/...` and `/admin/...` pick their role automatically.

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
│   ├── mock_data.py    TEMPORARY sample data, removed when the database is used
│   ├── template_helpers.py  date filters + sidebar/topbar variables
│   ├── blueprints/     Routes, grouped by who uses them:
│   │   ├── public/     home, events, event detail, style guide
│   │   ├── auth/       log in, register, profile
│   │   ├── student/    dashboard, tickets, certificates   (URLs: /dashboard, /tickets ...)
│   │   ├── organizer/  my events, participants, scan      (URLs: /organizer/...)
│   │   └── admin/      dashboard, events, users, reports  (URLs: /admin/...)
│   ├── services/       (next steps) algorithms, QR codes, certificates, stats
│   ├── templates/      HTML pages (Jinja2): base.html, layouts/, partials/, one folder per role
│   └── static/         css/cems.css, js/, img/
└── tests/              (next steps) pytest tests
```

How a page is built: a route function in `app/blueprints/<name>/routes.py` gets the data and calls `render_template()`. The page template **extends** a layout, the layout extends `base.html`, and repeated pieces come from `partials/macros.html`. In templates, links use the blueprint name: `url_for('public.events')`, `url_for('admin.users')`.

## Next phase (backend)

Replace `app/mock_data.py` with SQLAlchemy models, add Flask-Login for real login and roles, generate real QR codes and certificate PDFs, and make the forms save to the database.
