"""
Fixed lists used across the app (not data that changes, so not in the database).
"""

ROLES = ("student", "organizer", "admin")

# Bootstrap Icons name shown for each event category (categories themselves are in the database)
CATEGORY_ICONS = {
    "Technology": "cpu",
    "Sports": "trophy",
    "Workshop": "tools",
    "Culture": "music-note-beamed",
    "Seminar": "mic",
    "Social": "heart-pulse",
}
DEFAULT_ICON = "calendar-event"

DEPARTMENTS = ["BCA", "BBA", "BIM", "BBS"]
EVENT_DEPARTMENTS = ["All"] + DEPARTMENTS          # "All" = event open to every department
SEMESTERS = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"]

# Date filter on the events page: value in the URL -> label on the pill
WHEN_FILTERS = {"week": "Next 7 days", "month": "This month", "later": "Later"}

# How many items one page of a list shows
EVENTS_PER_PAGE = 9
ADMIN_ROWS_PER_PAGE = 10

# Banner upload rules
BANNER_EXTENSIONS = {"jpg", "jpeg", "png"}
BANNER_MAX_BYTES = 2 * 1024 * 1024                 # 2 MB

# Icon-only sidebar items for each role: endpoint (blueprint.function), icon, label.
# "also" = other pages that keep this button highlighted (e.g. a ticket under My tickets).
NAV = {
    "student": [
        {"endpoint": "student.dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "public.events", "icon": "calendar-event", "label": "Events", "also": ["public.event_detail"]},
        {"endpoint": "student.tickets", "icon": "ticket-perforated", "label": "My tickets", "also": ["student.ticket"]},
        {"endpoint": "student.certificates", "icon": "award", "label": "Certificates"},
        {"endpoint": "auth.profile", "icon": "person", "label": "Profile"},
    ],
    "organizer": [
        {"endpoint": "organizer.events", "icon": "calendar-check", "label": "My events",
         "also": ["organizer.participants", "organizer.event_form"]},
        {"endpoint": "organizer.scan", "icon": "qr-code-scan", "label": "Scan tickets"},
        {"endpoint": "auth.profile", "icon": "person", "label": "Profile"},
    ],
    "admin": [
        {"endpoint": "admin.dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "admin.events", "icon": "collection", "label": "Manage events", "also": ["admin.event_form"]},
        {"endpoint": "admin.organizers", "icon": "person-badge", "label": "Organizers",
         "also": ["admin.organizer_new", "admin.organizer_edit", "admin.organizer_reset_password"]},
        {"endpoint": "admin.users", "icon": "people", "label": "Users"},
        {"endpoint": "admin.reports", "icon": "bar-chart-line", "label": "Attendance & reports"},
        {"endpoint": "auth.profile", "icon": "person", "label": "Profile"},
    ],
}
