"""
Numbers for dashboards and charts, calculated from the database.
"""
from datetime import datetime, timedelta

from app.extensions import db
from app.models import Category, Event, Registration
from app.services.algorithms import attendance_percentage, recommend_events


def student_attendance(user, now=None):
    """(attended, should_have_attended, percent) for the attendance ring.
    should_have_attended = registered events that are over, plus any already attended."""
    now = now or datetime.now()
    regs = [r for r in user.registrations if r.status == "registered"]
    attended = sum(1 for r in regs if r.attended)
    due = sum(1 for r in regs if r.attended or r.event.end_at <= now)
    return attended, due, attendance_percentage(attended, due)


def student_activity(user, now=None):
    """Chart data: events attended per day (this week), per week (this month),
    per month (last 5 months). Same shape as the old mock ACTIVITY dict."""
    now = now or datetime.now()
    times = [r.checked_in_at for r in user.registrations if r.attended and r.checked_in_at]

    # this week, Monday to Sunday
    monday = (now - timedelta(days=now.weekday())).date()
    week = [sum(1 for t in times if t.date() == monday + timedelta(days=i)) for i in range(7)]

    # this month, week 1 = days 1-7, week 2 = days 8-14, ... (days 29-31 make a 5th week)
    first = now.replace(day=1)
    next_first = (first + timedelta(days=32)).replace(day=1)
    days_in_month = (next_first - first).days                  # 28, 29, 30 or 31
    weeks_in_month = (days_in_month + 6) // 7                  # 4 or 5
    month = [sum(1 for t in times if (t.year, t.month) == (now.year, now.month) and (t.day - 1) // 7 == i)
             for i in range(weeks_in_month)]

    # last 5 months, oldest first
    months = []
    y, m = now.year, now.month
    for _ in range(5):
        months.append((y, m))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    months.reverse()
    semester = [sum(1 for t in times if (t.year, t.month) == ym) for ym in months]

    return {
        "week": {"labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "values": week},
        "month": {"labels": [f"Week {i + 1}" for i in range(weeks_in_month)], "values": month},
        "semester": {"labels": [datetime(y, m, 1).strftime("%b") for y, m in months], "values": semester},
    }


def recommendations_for(user, how_many=2, now=None):
    """'For you' events for the student dashboard, using recommend_events() from algorithms.py.

    Candidates: events that have not started, are not cancelled, and that the student
    has not registered for (registered or waitlisted). The student vector uses their
    interests + the categories of events they attended."""
    now = now or datetime.now()
    mine = {r.event_id for r in user.registrations if r.status in ("registered", "waitlisted")}
    candidates = [e for e in db.session.scalars(
        db.select(Event).where(Event.start_at > now, Event.is_cancelled.is_(False))
        .order_by(Event.start_at)).all() if e.id not in mine]
    categories = [c.name for c in db.session.scalars(db.select(Category).order_by(Category.id)).all()]
    attended = [r.event.category_name for r in user.registrations if r.attended]
    return recommend_events(user, candidates, categories, attended, how_many)


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

def count(query):
    return db.session.scalar(query) or 0


def admin_overview(now=None):
    """Numbers for the admin dashboard tiles."""
    now = now or datetime.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    events = db.session.scalars(db.select(Event)).all()
    rows = attendance_rows(now)
    return {
        "registrations": count(db.select(db.func.count(Registration.id)).filter_by(status="registered")),
        "this_month": count(db.select(db.func.count(Registration.id))
                            .where(Registration.status == "registered", Registration.created_at >= month_start)),
        "events": len(events),
        "open": sum(1 for e in events if e.admin_status == "open"),
        "waitlist": count(db.select(db.func.count(Registration.id)).filter_by(status="waitlisted")),
        # one certificate for every attended registration of a finished event
        "certificates": sum(r["attended"] for r in rows if r["event"].time_status == "completed"),
        "avg_attendance": attendance_percentage(sum(r["attended"] for r in rows),
                                                sum(r["registered"] for r in rows)),
    }


def registration_trend(now=None, months=5):
    """New registrations per month for the last `months` months (oldest first), for the line chart."""
    now = now or datetime.now()
    keys = []
    y, m = now.year, now.month
    for _ in range(months):
        keys.append((y, m))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    keys.reverse()
    first = datetime(keys[0][0], keys[0][1], 1)
    dates = db.session.scalars(db.select(Registration.created_at)
                               .where(Registration.created_at >= first,
                                      Registration.status != "cancelled")).all()
    return {"labels": [datetime(y, m, 1).strftime("%b") for y, m in keys],
            "values": [sum(1 for d in dates if (d.year, d.month) == key) for key in keys]}


def attendance_rows(now=None):
    """One row per event that has started (ongoing or completed, not cancelled):
    registered, attended and attendance % — for the reports page, its chart and the CSV."""
    now = now or datetime.now()
    events = db.session.scalars(db.select(Event)
                                .where(Event.start_at <= now, Event.is_cancelled.is_(False))
                                .order_by(Event.start_at)).all()
    rows = []
    for e in events:
        registered, attended = e.registered, e.checked_in
        rows.append({"event": e, "registered": registered, "attended": attended,
                     "percent": attendance_percentage(attended, registered)})
    return rows


def waitlist_queue(limit=6):
    """The students waiting longest, across all events (first in, first out)."""
    return db.session.scalars(db.select(Registration).filter_by(status="waitlisted")
                              .order_by(Registration.created_at).limit(limit)).all()
