"""
Organizer pages: my events (create / edit / delete), participants, ticket scanning.
Only organizers can open them, and only for THEIR OWN events.
"""
from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.constants import ADMIN_ROWS_PER_PAGE
from app.decorators import role_required
from app.extensions import db
from app.forms import EventForm
from app.models import Event, Registration
from app.services.algorithms import attendance_percentage
from app.services.events import BannerError, delete_event, fill_form_choices, save_event

bp = Blueprint("organizer", __name__, url_prefix="/organizer")


def my_event_or_404(event_id):
    """The event, if it exists AND belongs to the logged-in organizer.
    Someone else's event -> 403, so organizers can't edit each other's events by changing the URL."""
    event = db.get_or_404(Event, event_id)
    if event.organizer_id != current_user.id:
        abort(403)
    return event


@bp.route("/events")
@role_required("organizer")
def events():
    now = datetime.now()
    query = (db.select(Event).where(Event.organizer_id == current_user.id)
             .order_by(Event.end_at < now, Event.start_at))       # finished events last
    page = db.paginate(query, page=request.args.get("page", 1, type=int),
                       per_page=ADMIN_ROWS_PER_PAGE, error_out=False)
    return render_template("organizer/events.html", events=page.items, page=page)


@bp.route("/events/new", methods=["GET", "POST"])
@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@role_required("organizer")
def event_form(event_id=None):
    event = my_event_or_404(event_id) if event_id else None
    form = EventForm(obj=event)                 # obj fills the fields when editing
    fill_form_choices(form, organizer_can_choose=False)
    if event and request.method == "GET":
        form.category.data = event.category_id
    if event:
        form.registered = event.registered

    if form.validate_on_submit():
        try:
            save_event(form, event, organizer_id=current_user.id)
            flash("Event saved.", "success")
            return redirect(url_for("organizer.events"))
        except BannerError as error:
            form.banner.errors.append(str(error))

    return render_template("admin/event_form.html", form=form, event=event,
                           form_action=request.path, back_url=url_for("organizer.events"),
                           back_label="My events")


@bp.route("/events/<int:event_id>/delete", methods=["POST"])
@role_required("organizer")
def event_delete(event_id):
    event = my_event_or_404(event_id)
    title = event.title
    delete_event(event)
    flash(f"Deleted “{title}”.", "success")
    return redirect(url_for("organizer.events"))


@bp.route("/events/<int:event_id>/participants")
@role_required("organizer")
def participants(event_id):
    event = my_event_or_404(event_id)
    regs = db.session.scalars(
        db.select(Registration).filter_by(event_id=event.id, status="registered")
        .order_by(Registration.created_at)).all()
    people = [{"name": r.user.name, "roll_no": r.user.roll_no or "–", "department": r.user.department or "–",
               "code": r.qr_token[:12].upper(), "checked_in": r.attended,
               "time": r.checked_in_at.strftime("%I:%M %p").lstrip("0") if r.checked_in_at else None}
              for r in regs]
    checked = sum(p["checked_in"] for p in people)
    return render_template("organizer/participants.html", event=event, people=people,
                           checked=checked, percent=attendance_percentage(checked, len(people)))


@bp.route("/scan")
@role_required("organizer")
def scan():
    now = datetime.now()
    my_events = db.session.scalars(
        db.select(Event).where(Event.organizer_id == current_user.id, Event.end_at >= now,
                               Event.is_cancelled.is_(False)).order_by(Event.start_at)).all()
    if not my_events:
        flash("You have no upcoming events to scan tickets for.", "info")
        return redirect(url_for("organizer.events"))

    chosen = request.args.get("event", type=int)
    event = next((e for e in my_events if e.id == chosen), my_events[0])

    # TEMPORARY until the check-in API step: scan.js checks codes against this list in the browser
    regs = [r for r in event.registrations if r.status == "registered"]
    tickets = {r.qr_token[:12].upper(): {"name": r.user.name, "roll_no": r.user.roll_no or "–",
                                         "checked_in": r.attended,
                                         "time": r.checked_in_at.strftime("%I:%M %p").lstrip("0")
                                         if r.checked_in_at else None} for r in regs}
    other = {}
    for e in my_events:
        if e.id != event.id:
            other.update({r.qr_token[:12].upper(): e.title for r in e.registrations})

    new = next((c for c, t in tickets.items() if not t["checked_in"]), None)
    done = next((c for c, t in tickets.items() if t["checked_in"]), None)
    wrong = next(iter(other), None)
    demo = [(label, code) for label, code in
            [("New", new), ("Already in", done), ("Wrong event", wrong)] if code]

    checked = sum(t["checked_in"] for t in tickets.values())
    return render_template("organizer/scan.html", event=event, my_events=my_events,
                           scan_data={"tickets": tickets, "other": other, "total": len(tickets)},
                           checked=checked, percent=attendance_percentage(checked, len(tickets)),
                           demo_codes=demo)
