"""
Student pages: dashboard, tickets, register / cancel, certificates.
Only logged-in students can open them (@role_required("student")).
"""
from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, send_file, url_for
from flask_login import current_user, login_required

from app.decorators import role_required
from app.extensions import db
from app.models import Certificate, Event, Registration
from app.services.certificates import certificate_pdf, is_eligible, issue_certificate
from app.services.qr import make_qr
from app.services.registration import RegistrationError, cancel_registration, register_for_event
from app.services.stats import recommendations_for, student_attendance

bp = Blueprint("student", __name__)

TICKET_FILTERS = {"upcoming": "Upcoming", "waitlisted": "Waitlisted",
                  "checked_in": "Checked in", "missed": "Missed"}


@bp.route("/dashboard")
@login_required
def dashboard():
    # Each role has its own home page (the logo and "Dashboard" links all point here)
    if current_user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if current_user.role == "organizer":
        return redirect(url_for("organizer.events"))

    now = datetime.now()
    my_regs = [r for r in current_user.registrations if r.status in ("registered", "waitlisted")]
    upcoming_tickets = sorted((r for r in my_regs if r.status == "registered" and r.event.end_at > now),
                              key=lambda r: r.event.start_at)
    my_event_ids = {r.event_id for r in my_regs}

    # "Upcoming events" list: open events the student has not registered for
    open_events = [e for e in db.session.scalars(
        db.select(Event).where(Event.start_at > now, Event.is_cancelled.is_(False))
        .order_by(Event.start_at)).all() if e.id not in my_event_ids]

    attended, due, percent = student_attendance(current_user, now)
    return render_template(
        "student/dashboard.html",
        next_ticket=upcoming_tickets[0] if upcoming_tickets else None,
        recommendations=recommendations_for(current_user, now=now),   # cosine similarity
        upcoming=open_events[:5],
        attended=attended,
        attendance_percent=percent,
        registered_total=due,
    )


@bp.route("/events/<int:event_id>/register", methods=["POST"])
@role_required("student")
def register(event_id):
    try:
        reg = register_for_event(current_user, event_id)
    except RegistrationError as error:
        flash(str(error), "error")
        return redirect(url_for("public.event_detail", event_id=event_id))

    if reg.status == "registered":
        flash("You're registered! Here is your ticket.", "success")
        return redirect(url_for("student.ticket", ticket_id=reg.id))
    flash(f"The event is full. You're number {reg.waitlist_position} on the waitlist — "
          f"you'll get a seat automatically if someone cancels.", "info")
    return redirect(url_for("public.event_detail", event_id=event_id))


@bp.route("/tickets/<int:ticket_id>/cancel", methods=["POST"])
@role_required("student")
def cancel(ticket_id):
    try:
        cancel_registration(current_user, ticket_id)
    except RegistrationError as error:
        flash(str(error), "error")
        return redirect(url_for("student.tickets"))
    flash("Your registration was cancelled.", "info")
    return redirect(url_for("student.tickets"))


@bp.route("/tickets")
@role_required("student")
def tickets():
    regs = [r for r in current_user.registrations if r.status != "cancelled"]
    order = {"upcoming": 0, "waitlisted": 1, "checked_in": 2, "missed": 3}
    # Upcoming first (soonest first), then past tickets (most recent first)
    regs.sort(key=lambda r: (order[r.ticket_status],
                             r.event.start_at.timestamp() * (1 if r.ticket_status in ("upcoming", "waitlisted") else -1)))
    counts = {k: sum(r.ticket_status == k for r in regs) for k in TICKET_FILTERS}
    return render_template("student/tickets.html", tickets=regs, counts=counts, status_labels=TICKET_FILTERS)


@bp.route("/tickets/<int:ticket_id>")
@role_required("student")
def ticket(ticket_id):
    reg = db.get_or_404(Registration, ticket_id)
    if reg.user_id != current_user.id:            # students only see their own tickets
        abort(404)
    qr_file = make_qr(reg.qr_token) if reg.status == "registered" else None   # re-creates a missing image
    return render_template("student/ticket.html", t=reg, qr_file=qr_file)


@bp.route("/certificates")
@role_required("student")
def certificates():
    """One certificate for every finished event the student was checked in to."""
    regs = sorted((r for r in current_user.registrations if is_eligible(r)),
                  key=lambda r: r.event.start_at, reverse=True)
    certs = [issue_certificate(r) for r in regs]          # creates the row (and number) the first time
    return render_template("student/certificates.html", certificates=certs)


@bp.route("/certificates/<int:certificate_id>/download")
@role_required("student")
def certificate_download(certificate_id):
    cert = db.get_or_404(Certificate, certificate_id)
    if cert.registration.user_id != current_user.id:      # only your own certificate
        abort(404)
    path = certificate_pdf(cert)
    return send_file(path, mimetype="application/pdf", as_attachment=True,
                     download_name=f"{cert.certificate_no}.pdf")
