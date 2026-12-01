"""
Admin pages: dashboard, manage events, organizers, users, attendance reports (+ CSV export).
Only admins can open them (@role_required("admin")).
"""
import csv
import io
from datetime import datetime

from flask import Blueprint, Response, abort, flash, make_response, redirect, render_template, request, url_for
from flask_login import current_user

from app.constants import ADMIN_ROWS_PER_PAGE, ROLES
from app.decorators import role_required
from app.extensions import db
from app.forms import EventForm, OrganizerForm, SetPasswordForm
from app.models import Category, Event, Registration, User
from app.services.algorithms import attendance_percentage
from app.services.events import BannerError, delete_event, fill_form_choices, save_event
from app.services.stats import admin_overview, attendance_rows, waitlist_queue

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("")
@role_required("admin")
def dashboard():
    now = datetime.now()
    # The 5 nearest open/full events, then the 2 most recently finished ones
    active = db.session.scalars(db.select(Event)
                                .where(Event.end_at >= now, Event.is_cancelled.is_(False))
                                .order_by(Event.start_at).limit(5)).all()
    done = db.session.scalars(db.select(Event)
                              .where(Event.end_at < now, Event.is_cancelled.is_(False))
                              .order_by(Event.start_at.desc()).limit(2)).all()
    # the line chart loads its data from /api/admin/trend (see charts.js)
    return render_template("admin/dashboard.html", stats=admin_overview(now),
                           events=active + done, waitlist=waitlist_queue())


# ---------------------------------------------------------------------------
# Manage events (database)
# ---------------------------------------------------------------------------

@bp.route("/events")
@role_required("admin")
def events():
    now = datetime.now()
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    category = request.args.get("category", "")

    # Seats taken per event, counted inside the database (used for the "Full" filter)
    taken = (db.select(db.func.count(Registration.id))
             .where(Registration.event_id == Event.id, Registration.status == "registered")
             .scalar_subquery())
    upcoming = (Event.start_at > now) & Event.is_cancelled.is_(False)
    is_full = upcoming & (taken >= Event.capacity)

    query = db.select(Event).join(Event.category).order_by(Event.start_at.desc())
    if q:
        # SQL: title LIKE '%q%' OR venue LIKE '%q%'
        query = query.where(Event.title.contains(q, autoescape=True) | Event.venue.contains(q, autoescape=True))
    if category:
        query = query.where(Category.name == category)
    if status == "open":
        query = query.where(Event.is_cancelled.is_(False), Event.end_at >= now, ~is_full)
    elif status == "full":
        query = query.where(is_full)
    elif status == "done":
        query = query.where(Event.is_cancelled.is_(False), Event.end_at < now)
    elif status == "cancelled":
        query = query.where(Event.is_cancelled.is_(True))

    page = db.paginate(query, page=request.args.get("page", 1, type=int),
                       per_page=ADMIN_ROWS_PER_PAGE, error_out=False)
    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    return render_template("admin/events.html", events=page.items, page=page, categories=categories,
                           current={"q": q, "status": status, "category": category})


@bp.route("/events/new", methods=["GET", "POST"])
@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def event_form(event_id=None):
    event = db.get_or_404(Event, event_id) if event_id else None
    form = EventForm(obj=event)                 # obj fills the fields when editing
    fill_form_choices(form, organizer_can_choose=True)
    if event and request.method == "GET":
        form.category.data = event.category_id  # field names differ from the model columns
        form.organizer.data = event.organizer_id
    if event:
        form.registered = event.registered

    if form.validate_on_submit():
        try:
            save_event(form, event)
            flash("Event saved.", "success")
            return redirect(url_for("admin.events"))
        except BannerError as error:
            form.banner.errors.append(str(error))

    return render_template("admin/event_form.html", form=form, event=event,
                           form_action=request.path, back_url=url_for("admin.events"),
                           back_label="Manage events")


@bp.route("/events/<int:event_id>/delete", methods=["POST"])
@role_required("admin")
def event_delete(event_id):
    event = db.get_or_404(Event, event_id)
    title = event.title
    delete_event(event)
    flash(f"Deleted “{title}” and its registrations.", "success")
    return redirect(url_for("admin.events"))


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

@bp.route("/users")
@role_required("admin")
def users():
    q = request.args.get("q", "").strip()
    role = request.args.get("role", "")
    query = db.select(User).order_by(User.role, User.name)
    if q:
        query = query.where(User.name.contains(q, autoescape=True) | User.email.contains(q, autoescape=True))
    if role in ROLES:
        query = query.where(User.role == role)
    page = db.paginate(query, page=request.args.get("page", 1, type=int),
                       per_page=ADMIN_ROWS_PER_PAGE, error_out=False)
    counts = {r: db.session.scalar(db.select(db.func.count(User.id)).filter_by(role=r)) for r in ROLES}
    return render_template("admin/users.html", users=page.items, page=page, counts=counts,
                           current={"q": q, "role": role})


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def change_role(user_id):
    user = db.get_or_404(User, user_id)
    new_role = request.form.get("role", "")
    if new_role not in ROLES:
        abort(400)
    if user.id == current_user.id and new_role != "admin":
        # stops the last admin from locking everyone out of the admin pages
        flash("You can't remove your own admin role.", "error")
    else:
        user.role = new_role
        db.session.commit()
        flash(f"{user.name} is now {'an' if new_role == 'admin' else 'a'} {new_role}.", "success")
    # back to the same list page (the form sends the current search/filter/page as hidden fields)
    keep = {k: request.form[k] for k in ("q", "role_filter", "page") if request.form.get(k)}
    if "role_filter" in keep:
        keep["role"] = keep.pop("role_filter")
    return redirect(url_for("admin.users", **keep))


# ---------------------------------------------------------------------------
# Attendance & reports
# ---------------------------------------------------------------------------

def report_totals(rows):
    registered = sum(r["registered"] for r in rows)
    attended = sum(r["attended"] for r in rows)
    return {"registered": registered, "attended": attended,
            "percent": attendance_percentage(attended, registered)}


@bp.route("/reports")
@role_required("admin")
def reports():
    rows = attendance_rows()     # the bar chart loads the same numbers from /api/admin/attendance
    return render_template("admin/reports.html", rows=rows, totals=report_totals(rows))


@bp.route("/reports.csv")
@role_required("admin")
def reports_csv():
    """Download the attendance table as a CSV file (opens in Excel)."""
    rows = attendance_rows()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Event", "Category", "Date", "Venue", "Organizer", "Registered", "Attended", "Attendance %"])
    for r in rows:
        e = r["event"]
        writer.writerow([e.title, e.category_name, e.start_at.strftime("%Y-%m-%d %H:%M"), e.venue,
                         e.organizer.name, r["registered"], r["attended"], r["percent"]])
    totals = report_totals(rows)
    writer.writerow(["Total", "", "", "", "", totals["registered"], totals["attended"], totals["percent"]])
    filename = f"cems-attendance-{datetime.now():%Y-%m-%d}.csv"
    # "\ufeff" (BOM) at the start tells Excel the file is UTF-8, so Nepali/special characters show correctly
    return Response("\ufeff" + buffer.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


# ---------------------------------------------------------------------------
# Organizers (accounts made and managed by the admin)
# ---------------------------------------------------------------------------

def organizer_or_404(user_id):
    """Only organizer accounts can be managed on these pages."""
    user = db.get_or_404(User, user_id)
    if user.role != "organizer":
        abort(404)
    return user


def show_credentials_once(user, password, heading):
    """Show the new login details ONE time, as the direct answer to the form.
    The plain password is not saved anywhere (not in the database, the session or a log);
    'no-store' tells the browser not to keep this page in its cache either."""
    response = make_response(render_template("admin/organizer_credentials.html",
                                             organizer=user, password=password, heading=heading))
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.route("/organizers")
@role_required("admin")
def organizers():
    q = request.args.get("q", "").strip()
    query = db.select(User).filter_by(role="organizer").order_by(User.is_active.desc(), User.name)
    if q:
        query = query.where(User.name.contains(q, autoescape=True) | User.email.contains(q, autoescape=True))
    page = db.paginate(query, page=request.args.get("page", 1, type=int),
                       per_page=ADMIN_ROWS_PER_PAGE, error_out=False)
    return render_template("admin/organizers.html", organizers=page.items, page=page, q=q)


@bp.route("/organizers/new", methods=["GET", "POST"])
@role_required("admin")
def organizer_new():
    form = OrganizerForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(), email=form.email.data.strip().lower(),
                    role="organizer", department=form.department.data or None,
                    must_change_password=True,          # they choose their own password at first login
                    created_by=current_user.id)
        user.set_password(form.password.data)           # only the hash is saved
        db.session.add(user)
        db.session.commit()
        return show_credentials_once(user, form.password.data, "Organizer added")
    return render_template("admin/organizer_form.html", form=form, organizer=None)


@bp.route("/organizers/<int:user_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def organizer_edit(user_id):
    user = organizer_or_404(user_id)
    form = OrganizerForm(obj=user)
    del form.password                                   # passwords are changed with "Reset password"
    form.editing_id = user.id
    if form.validate_on_submit():
        user.name = form.name.data.strip()
        user.email = form.email.data.strip().lower()
        user.department = form.department.data or None
        db.session.commit()
        flash(f"Saved changes for {user.name}.", "success")
        return redirect(url_for("admin.organizers"))
    return render_template("admin/organizer_form.html", form=form, organizer=user)


@bp.route("/organizers/<int:user_id>/reset-password", methods=["GET", "POST"])
@role_required("admin")
def organizer_reset_password(user_id):
    user = organizer_or_404(user_id)
    form = SetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.must_change_password = True                # must pick their own again at next login
        user.failed_logins, user.locked_until = 0, None  # a reset also unlocks the account
        db.session.commit()
        return show_credentials_once(user, form.password.data, "Password reset")
    return render_template("admin/organizer_password.html", form=form, organizer=user)


@bp.route("/organizers/<int:user_id>/toggle-active", methods=["POST"])
@role_required("admin")
def organizer_toggle_active(user_id):
    user = organizer_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    if user.is_active:
        flash(f"{user.name} can log in again.", "success")
    else:
        flash(f"{user.name} is deactivated and can no longer log in.", "info")
    return redirect(url_for("admin.organizers"))


@bp.route("/organizers/<int:user_id>/delete", methods=["POST"])
@role_required("admin")
def organizer_delete(user_id):
    user = organizer_or_404(user_id)
    if user.organized_events:
        # events.organizer_id can't be empty: deleting would break their events
        flash(f"{user.name} still runs {len(user.organized_events)} event(s). Give those events to another "
              f"organizer first, or deactivate this account instead.", "error")
        return redirect(url_for("admin.organizers"))
    name = user.name
    db.session.delete(user)
    db.session.commit()
    flash(f"Deleted the account of {name}.", "success")
    return redirect(url_for("admin.organizers"))
