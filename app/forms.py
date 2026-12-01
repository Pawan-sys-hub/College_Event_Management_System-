"""
Forms (Flask-WTF). Each form checks the data on the SERVER, even though main.js
already checks it in the browser: browser checks can be switched off, server checks cannot.
Every FlaskForm also checks the CSRF token automatically.
"""
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (BooleanField, DateTimeLocalField, IntegerField, PasswordField,
                     SelectField, StringField, TextAreaField)
from wtforms.validators import DataRequired, InputRequired, Length, NumberRange, Regexp, ValidationError

from app.constants import BANNER_EXTENSIONS, BANNER_MAX_BYTES, DEPARTMENTS, EVENT_DEPARTMENTS, SEMESTERS
from app.extensions import db
from app.models import User

DATETIME_FORMAT = "%Y-%m-%dT%H:%M"      # what <input type="datetime-local"> sends

def required(label):
    """DataRequired with a clear message, e.g. 'Venue is required.'"""
    return DataRequired(message=f"{label} is required.")


# Simple email check: something@something.something, no spaces
EMAIL = Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", message="Enter a valid email, e.g. you@college.edu.np.")


class LoginForm(FlaskForm):
    email = StringField("College email", validators=[required("College email"), EMAIL])
    password = PasswordField("Password", validators=[required("Password")])
    remember = BooleanField("Remember me")


class RegisterForm(FlaskForm):
    """Sign-up is for students only. Organizers and admins are created by an admin / seed.py."""
    name = StringField("Full name", validators=[
        required("Full name"), Length(min=3, max=100, message="Full name must be at least 3 characters.")])
    email = StringField("College email", validators=[required("College email"), EMAIL, Length(max=120)])
    department = SelectField("Department", choices=[("", "Choose…")] + [(d, d) for d in DEPARTMENTS],
                             validators=[DataRequired(message="Please choose the department.")])
    semester = SelectField("Semester", choices=[("", "Choose…")] + [(s, s) for s in SEMESTERS],
                           validators=[DataRequired(message="Please choose the semester.")])
    roll_no = StringField("Roll no.", validators=[required("Roll no."),
                                                  Regexp(r"^[0-9]{1,6}$", message="Roll no. must be a number.")])
    password = PasswordField("Password", validators=[
        required("Password"), Length(min=8, max=128, message="Password must be at least 8 characters.")])

    def validate_email(self, field):
        """WTForms runs validate_<field> automatically: stop a second account with the same email."""
        email = field.data.strip().lower()
        if db.session.scalar(db.select(User).filter_by(email=email)):
            raise ValidationError("An account with this email already exists.")


class EventForm(FlaskForm):
    """Create / edit an event (admins and organizers).
    The choices for category and organizer come from the database, so the route fills them in."""
    title = StringField("Event title", validators=[
        required("Event title"), Length(min=4, max=120, message="Title must be 4 to 120 characters.")])
    category = SelectField("Category", coerce=int,
                           validators=[DataRequired(message="Please choose the category.")])
    department = SelectField("Department", choices=[(d, d) for d in EVENT_DEPARTMENTS])
    organizer = SelectField("Organizer", coerce=int,
                            validators=[DataRequired(message="Please choose the organizer.")])
    description = TextAreaField("Description", validators=[
        required("Description"), Length(min=20, max=600, message="Description must be 20 to 600 characters.")])
    start_at = DateTimeLocalField("Starts", format=DATETIME_FORMAT, validators=[DataRequired(message="Choose when the event starts.")])
    end_at = DateTimeLocalField("Ends", format=DATETIME_FORMAT,
                               validators=[DataRequired(message="Choose when the event ends.")])
    registration_deadline = DateTimeLocalField("Registration closes", format=DATETIME_FORMAT,
                                               validators=[DataRequired(message="Choose when registration closes.")])
    venue = StringField("Venue", validators=[
        required("Venue"), Length(min=3, max=120, message="Venue must be 3 to 120 characters.")])
    capacity = IntegerField("Capacity (seats)",
                            # InputRequired, not DataRequired: DataRequired would treat 0 as "empty"
                            validators=[InputRequired(), NumberRange(min=1, max=5000,
                                                                    message="Capacity must be between 1 and 5000.")])
    banner = FileField("Banner", validators=[FileAllowed(BANNER_EXTENSIONS, "Only JPG or PNG images.")])

    # registered = seats already taken (set by the route when editing), so capacity can't go below it
    registered = 0

    def validate_end_at(self, field):
        if self.start_at.data and field.data and field.data <= self.start_at.data:
            raise ValidationError("The event must end after it starts.")

    def validate_registration_deadline(self, field):
        if self.start_at.data and field.data and field.data >= self.start_at.data:
            raise ValidationError("Registration must close before the event starts.")

    def validate_capacity(self, field):
        if field.data is not None and field.data < self.registered:
            raise ValidationError(f"{self.registered} students are already registered, "
                                  f"so capacity can't be lower than that.")

    def validate_banner(self, field):
        """Size check (2 MB). The file type is checked by FileAllowed above and by
        save_banner(), which also checks that the file really is an image."""
        file = field.data
        if file and hasattr(file, "stream"):
            file.stream.seek(0, 2)            # jump to the end to measure the size
            size = file.stream.tell()
            file.stream.seek(0)               # back to the start so it can be saved
            if size > BANNER_MAX_BYTES:
                raise ValidationError("Image must be smaller than 2 MB.")


# ---------------------------------------------------------------------------
# Admin: organizer accounts
# ---------------------------------------------------------------------------

def strong_password(form, field):
    """Validator: the password must pass the rules in services/passwords.py."""
    from app.services.passwords import strength_message
    message = strength_message(field.data or "")
    if message:
        raise ValidationError(message)


class OrganizerForm(FlaskForm):
    """Add or edit an organizer. `password` is only used when adding
    (editing uses Reset password instead), so the route removes it for edits."""
    name = StringField("Full name", validators=[
        required("Full name"), Length(min=3, max=100, message="Full name must be at least 3 characters.")])
    email = StringField("Email", validators=[required("Email"), EMAIL, Length(max=120)])
    department = SelectField("Department", choices=[("", "None")] + [(d, d) for d in DEPARTMENTS])
    password = PasswordField("Password", validators=[required("Password"), strong_password])

    # set by the route when editing, so the unique-email check ignores this organizer's own email
    editing_id = None

    def validate_email(self, field):
        email = field.data.strip().lower()
        other = db.session.scalar(db.select(User).filter_by(email=email))
        if other and other.id != self.editing_id:
            raise ValidationError("An account with this email already exists.")


class SetPasswordForm(FlaskForm):
    """Admin resets an organizer's password (the organizer must change it at next login)."""
    password = PasswordField("New password", validators=[required("New password"), strong_password])
