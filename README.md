# CEMS – College Event Management System

BCA 6th semester, Project II (Tribhuvan University).
**Frontend phase:** every page works, but the data is mock data in `app.py`. There is no database or real login yet.

## Run it

```bash
python3 -m venv venv                 # first time only
source venv/bin/activate
pip install -r requirements.txt      # first time only
python app.py
```

Open http://127.0.0.1:5000/. To see the other roles, add `?role=organizer` or `?role=admin`, or use the eye menu in the top bar. Pages under `/organizer/...` and `/admin/...` pick their role automatically.

## Pages

| URL | What it is | Template |
|---|---|---|
| `/` | Home: hero, search, categories, upcoming events | `public/home.html` |
| `/events` | All events with search and filters | `public/events.html` |
| `/events/<id>` | One event: details, seats ring, Register | `public/event_detail.html` |
| `/events/<id>/calendar.ics` | "Add to calendar" file | (made in `app.py`) |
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
├── app.py              Flask app: mock data + one function per page (route)
├── requirements.txt    Python packages to install (Flask)
├── templates/          HTML pages (Jinja2)
│   ├── base.html       Skeleton of every page: <head>, fonts, CSS, JS
│   ├── layouts/        public.html (top navbar) and app.html (sidebar + topbar)
│   ├── partials/       Pieces reused on many pages: logo, sidebar, topbar, macros
│   ├── public/         Pages for visitors who are not logged in
│   ├── student/        Student pages
│   ├── organizer/      Organizer pages
│   ├── admin/          Admin pages
│   └── errors/         404 page
└── static/             Files sent to the browser as they are
    ├── css/cems.css    The design system: colours (CSS variables) and all styles
    ├── js/main.js      Used on every page: form validation, toasts, share, tooltips
    ├── js/charts.js    Shared Chart.js setup (same look for every chart)
    ├── js/dashboard.js Student dashboard chart and tabs
    ├── js/scan.js      QR scanning on the organizer scan page
    └── img/            Favicon, logo, placeholder QR
```

How a page is built: `app.py` gets the data and calls `render_template()`. The page template **extends** a layout, the layout extends `base.html`, and repeated pieces come from `partials/macros.html`.

## Next phase (backend)

Replace the lists in `app.py` with SQLAlchemy models, add Flask-Login for real login and roles, generate real QR codes and certificate PDFs, and make the forms save to the database.
