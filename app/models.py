"""
Database tables, written as SQLAlchemy models (one class = one table).

    users ─┬─< events             (an organizer runs many events)
           └─< registrations >─── events
                    │
                    └── certificates (one per attended registration)
    categories ─< events

After changing this file:  flask --app run db migrate -m "what changed"
                           flask --app run db upgrade
"""
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.constants import CATEGORY_ICONS, DEFAULT_ICON
from app.extensions import db
from app.services.algorithms import event_status


# ---------------------------------------------------------------------------
# users
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("student", "organizer", "admin", name="user_role"),
                     nullable=False, default="student")
    department = db.Column(db.String(50))
    semester = db.Column(db.String(10))          # students only, e.g. "6th"
    roll_no = db.Column(db.String(20))           # students only
    interests = db.Column(db.String(255), default="")   # "Technology,Workshop,Seminar"
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    # ----- account management (added in migration "organizer accounts") -----
    # is_active: an admin can deactivate an account. This column replaces Flask-Login's
    # UserMixin.is_active, so login_user() refuses inactive users automatically.
    # server_default = the value MySQL gives to rows that already exist.
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    # True for accounts made by an admin: the user must choose their own password first
    must_change_password = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    # Which admin created this account (NULL for self-registered students and the first admin)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # Login lockout: wrong passwords in a row, and until when the account is locked
    failed_logins = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    locked_until = db.Column(db.DateTime, nullable=True)

    creator = db.relationship("User", remote_side=[id], foreign_keys=[created_by])

    # Events this user organizes, and this user's registrations
    organized_events = db.relationship("Event", back_populates="organizer")
    registrations = db.relationship("Registration", back_populates="user",
                                    cascade="all, delete-orphan")

    # ----- passwords: only the hash is stored, never the password itself -----
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # ----- small helpers used by the templates -----
    @property
    def interest_list(self):
        """'Technology,Workshop' -> ['Technology', 'Workshop']"""
        return [i for i in (self.interests or "").split(",") if i]

    @property
    def initials(self):
        """'Sita Sharma' -> 'SS'"""
        return "".join(part[0] for part in self.name.split()[:2]).upper()

    @property
    def program(self):
        """Short line under the name: 'BCA 6th Semester' or 'Event Organizer'."""
        if self.role == "student":
            return f"{self.department} {self.semester} Semester"
        return "Event Organizer" if self.role == "organizer" else "Administrator"

    @property
    def joined(self):
        return self.created_at

    def __str__(self):
        return self.name


# ---------------------------------------------------------------------------
# categories
# ---------------------------------------------------------------------------
class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    events = db.relationship("Event", back_populates="category")

    @property
    def icon(self):
        return CATEGORY_ICONS.get(self.name, DEFAULT_ICON)

    def __str__(self):          # so {{ event.category }} prints the name
        return self.name


# ---------------------------------------------------------------------------
# events
# ---------------------------------------------------------------------------
class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    department = db.Column(db.String(50), nullable=False, default="All")   # "All" = everyone
    venue = db.Column(db.String(120), nullable=False)
    start_at = db.Column(db.DateTime, nullable=False, index=True)   # index: lists sort/filter by date
    end_at = db.Column(db.DateTime, nullable=False)
    registration_deadline = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    organizer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    banner = db.Column(db.String(255))            # file name in static/uploads/banners/
    is_cancelled = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    category = db.relationship("Category", back_populates="events")
    organizer = db.relationship("User", back_populates="organized_events")
    registrations = db.relationship("Registration", back_populates="event",
                                    cascade="all, delete-orphan")   # delete event -> delete its registrations

    # ----- numbers shown on cards and rings -----
    @property
    def registered(self):
        """Seats taken = registrations with status 'registered' (not waitlisted or cancelled)."""
        return sum(1 for r in self.registrations if r.status == "registered")

    @property
    def waitlisted(self):
        return sum(1 for r in self.registrations if r.status == "waitlisted")

    @property
    def checked_in(self):
        return sum(1 for r in self.registrations if r.status == "registered" and r.attended)

    @property
    def seats_left(self):
        return max(self.capacity - self.registered, 0)

    @property
    def percent(self):
        """How full the event is, 0-100 (for the ring)."""
        return round(self.registered * 100 / self.capacity) if self.capacity else 0

    # ----- status -----
    @property
    def time_status(self):
        """upcoming / ongoing / completed / cancelled, from algorithms.event_status()."""
        return event_status(self, datetime.now())

    @property
    def is_full(self):
        return self.seats_left == 0

    @property
    def status(self):
        """Status shown on badges: like time_status, but an upcoming event with no seats is 'full'."""
        s = self.time_status
        return "full" if s == "upcoming" and self.is_full else s

    @property
    def admin_status(self):
        """Short admin labels: open / full / done / cancelled."""
        return {"upcoming": "open", "ongoing": "open", "full": "full",
                "completed": "done", "cancelled": "cancelled"}[self.status]

    @property
    def registration_open(self):
        return self.time_status == "upcoming" and datetime.now() < self.registration_deadline

    # ----- names the templates already use -----
    @property
    def icon(self):
        return self.category.icon if self.category else DEFAULT_ICON

    @property
    def category_name(self):
        return self.category.name if self.category else ""

    @property
    def date(self):
        return self.start_at.date()

    @property
    def time(self):
        """'10:00 AM'"""
        return self.start_at.strftime("%I:%M %p").lstrip("0")

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# registrations
# ---------------------------------------------------------------------------
class Registration(db.Model):
    __tablename__ = "registrations"
    # One student can register for one event only once
    __table_args__ = (db.UniqueConstraint("user_id", "event_id", name="uq_registration_user_event"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    status = db.Column(db.Enum("registered", "waitlisted", "cancelled", name="registration_status"),
                       nullable=False, default="registered", index=True)
    qr_token = db.Column(db.String(64), unique=True, nullable=False)   # secret code inside the QR
    attended = db.Column(db.Boolean, nullable=False, default=False)
    checked_in_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)  # FIFO waitlist order

    user = db.relationship("User", back_populates="registrations")
    event = db.relationship("Event", back_populates="registrations")
    certificate = db.relationship("Certificate", back_populates="registration", uselist=False,
                                  cascade="all, delete-orphan")

    # ----- helpers used by the templates -----
    @property
    def code(self):
        """Short registration ID printed on the ticket, typed by hand if the QR can't be scanned.
        The QR itself holds the long secret qr_token."""
        return f"CEMS-{self.id:05d}"

    @property
    def ticket_status(self):
        """What the student sees on the ticket:
        waitlisted / cancelled / checked_in / missed (event over, never scanned) / upcoming."""
        if self.status in ("waitlisted", "cancelled"):
            return self.status
        if self.attended:
            return "checked_in"
        if self.event.time_status == "completed":
            return "missed"
        return "upcoming"

    @property
    def status_label(self):
        return {"upcoming": "Upcoming", "checked_in": "Checked in", "missed": "Missed",
                "waitlisted": "Waitlisted", "cancelled": "Cancelled"}[self.ticket_status]

    @property
    def waitlist_position(self):
        """1 = next to get a seat. None if not on the waitlist.
        Counts waitlisted registrations of the same event that joined earlier (FIFO)."""
        if self.status != "waitlisted":
            return None
        return 1 + sum(1 for r in self.event.registrations
                       if r.status == "waitlisted" and r.created_at < self.created_at)

    @property
    def checked_in_time(self):
        """'10:04 AM', or None"""
        return self.checked_in_at.strftime("%I:%M %p").lstrip("0") if self.checked_in_at else None


# ---------------------------------------------------------------------------
# certificates
# ---------------------------------------------------------------------------
class Certificate(db.Model):
    __tablename__ = "certificates"

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.Integer, db.ForeignKey("registrations.id"),
                                unique=True, nullable=False)
    certificate_no = db.Column(db.String(40), unique=True, nullable=False)
    issued_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    registration = db.relationship("Registration", back_populates="certificate")
