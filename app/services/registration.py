"""
Registering for an event, cancelling, and the FIFO waitlist.

register_for_event(user, event_id)
    1. check login (only students)
    2. check the registration deadline
    3. duplicate check (already registered / waitlisted?)
    4. has_time_clash() with the student's other events
    5. LOCK the event row: SELECT ... FOR UPDATE
    6. seats left?  yes -> "registered" + QR ticket
                    no  -> "waitlisted"
    7. commit (this also releases the lock)

Why the lock (step 5)? Two students press Register for the LAST seat at the same moment.
Without a lock, both count "1 seat left" and both get in -> overbooked.
with_for_update() makes MySQL lock the event row: the second request waits until the
first one commits, then counts again and sees 0 seats -> it goes to the waitlist.

cancel_registration(user, registration_id)
    set "cancelled"; if a seat became free, the OLDEST waitlisted student gets it
    (next_from_waitlist(), first in first out).
"""
from datetime import datetime

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Event, Registration
from app.services.algorithms import has_time_clash, next_from_waitlist
from app.services.qr import delete_qr, make_qr, new_token


class RegistrationError(Exception):
    """A rule stopped the registration; the message is shown to the student."""


def lock_event(event_id):
    """SELECT * FROM events WHERE id = ? FOR UPDATE
    Other transactions that want this row wait until we commit or roll back."""
    return db.session.scalar(db.select(Event).filter_by(id=event_id).with_for_update())


def seats_taken(event_id):
    """Count 'registered' rows in the database (fresh count, not a cached value)."""
    return db.session.scalar(db.select(db.func.count(Registration.id))
                             .filter_by(event_id=event_id, status="registered"))


def register_for_event(user, event_id, now=None):
    """Register `user` for the event. Returns the Registration (status registered or waitlisted).
    Raises RegistrationError with a friendly message if a rule is broken."""
    now = now or datetime.now()

    # 1. login + role
    if user is None or not user.is_authenticated or user.role != "student":
        raise RegistrationError("Only logged-in students can register for events.")

    event = db.session.get(Event, event_id)
    if event is None:
        raise RegistrationError("This event does not exist.")

    # 2. deadline (and the event must not be cancelled or already started)
    if event.is_cancelled:
        raise RegistrationError("This event was cancelled.")
    if now >= event.registration_deadline or now >= event.start_at:
        raise RegistrationError("Registration for this event is closed.")

    # 3. duplicate check
    existing = db.session.scalar(db.select(Registration).filter_by(user_id=user.id, event_id=event.id))
    if existing and existing.status == "registered":
        raise RegistrationError("You are already registered for this event.")
    if existing and existing.status == "waitlisted":
        raise RegistrationError("You are already on the waitlist for this event.")

    # 4. time clash with the student's other (not cancelled) events
    my_events = [r.event for r in user.registrations
                 if r.status in ("registered", "waitlisted") and r.event_id != event.id]
    clash = has_time_clash(event, my_events)
    if clash:
        raise RegistrationError(f"This event clashes with “{clash.title}”, which you are already registered for.")

    # 5. lock the event row, then count seats (inside the lock, so the count can't change under us)
    event = lock_event(event.id)
    status = "registered" if seats_taken(event.id) < event.capacity else "waitlisted"

    # 6. save. A cancelled registration is reused (the table allows one row per student per event).
    if existing:                                   # was cancelled before
        reg = existing
        reg.status = status
        reg.created_at = now                       # joins the BACK of the waitlist
        reg.attended, reg.checked_in_at = False, None
        reg.qr_token = new_token()                 # old ticket stays invalid
    else:
        reg = Registration(user_id=user.id, event_id=event.id, status=status,
                           qr_token=new_token(), created_at=now)
        db.session.add(reg)

    try:
        db.session.commit()                        # 7. commit = save + release the lock
    except IntegrityError:                         # UNIQUE(user_id, event_id): a double click got here first
        db.session.rollback()
        raise RegistrationError("You are already registered for this event.")

    if reg.status == "registered":
        make_qr(reg.qr_token)                      # QR image only for real tickets
    return reg


def promote_from_waitlist(event):
    """Give a free seat to the oldest waitlisted student (FIFO). Returns them, or None.
    Must be called while the event row is locked."""
    if seats_taken(event.id) >= event.capacity:
        return None
    waiting = db.session.scalars(db.select(Registration)
                                 .filter_by(event_id=event.id, status="waitlisted")).all()
    lucky = next_from_waitlist(waiting)
    if lucky:
        lucky.status = "registered"
    return lucky


def cancel_registration(user, registration_id, now=None):
    """Cancel the student's own registration. Returns the promoted Registration (or None)."""
    now = now or datetime.now()
    reg = db.session.get(Registration, registration_id)
    if reg is None or reg.user_id != user.id:
        raise RegistrationError("Ticket not found.")
    if reg.status == "cancelled":
        raise RegistrationError("This registration is already cancelled.")
    if now >= reg.event.start_at:
        raise RegistrationError("You can't cancel after the event has started.")

    event = lock_event(reg.event_id)               # same lock as registering: no seat is given twice
    was_registered = reg.status == "registered"
    reg.status = "cancelled"
    old_token = reg.qr_token
    promoted = promote_from_waitlist(event) if was_registered else None
    db.session.commit()

    delete_qr(old_token)                           # the old ticket image is no longer valid
    if promoted:
        make_qr(promoted.qr_token)
    return promoted
