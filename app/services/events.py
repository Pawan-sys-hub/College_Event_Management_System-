"""
Event create / edit / delete and banner uploads.
Used by BOTH the admin and the organizer blueprints, so the rules live in one place.
"""
import os
import uuid

from flask import current_app
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from app.constants import BANNER_EXTENSIONS
from app.extensions import db
from app.models import Category, Event, User


class BannerError(Exception):
    """The uploaded file is not a usable image."""


# ---------------------------------------------------------------------------
# Form choices
# ---------------------------------------------------------------------------

def fill_form_choices(form, organizer_can_choose):
    """Put the database values into the drop-downs of an EventForm.
    organizer_can_choose: True for admins (pick any organizer). For organizers the
    field is removed, because they always create events for themselves."""
    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    form.category.choices = [(0, "Choose…")] + [(c.id, c.name) for c in categories]
    if organizer_can_choose:
        organizers = db.session.scalars(
            db.select(User).filter_by(role="organizer").order_by(User.name)).all()
        form.organizer.choices = [(0, "Choose…")] + [(u.id, u.name) for u in organizers]
    else:
        del form.organizer


# ---------------------------------------------------------------------------
# Banner upload
# ---------------------------------------------------------------------------

def banner_folder():
    folder = current_app.config["BANNER_FOLDER"]
    os.makedirs(folder, exist_ok=True)       # the folder is not in git, so create it when needed
    return folder


def save_banner(file):
    """Check and save an uploaded banner. Returns the new file name.

    Safety steps:
      1. secure_filename() removes dangerous parts like '../' from the name
      2. only .jpg / .jpeg / .png extensions
      3. Pillow opens the file to make sure it REALLY is a JPEG or PNG
         (a virus renamed to photo.jpg fails here)
      4. the saved name is random (uuid), so two uploads never overwrite each other
    The 2 MB size limit is checked by EventForm.validate_banner."""
    name = secure_filename(file.filename or "")
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in BANNER_EXTENSIONS:
        raise BannerError("Only JPG or PNG images.")

    try:
        image = Image.open(file.stream)
        image.verify()                         # reads the file and checks it is a valid image
        if image.format not in ("JPEG", "PNG"):
            raise BannerError("Only JPG or PNG images.")
    except (UnidentifiedImageError, OSError):
        raise BannerError("This file is not a valid image.")
    file.stream.seek(0)                        # verify() read the file; go back to the start

    new_name = f"{uuid.uuid4().hex}.{'jpg' if ext == 'jpeg' else ext}"
    file.save(os.path.join(banner_folder(), new_name))
    return new_name


def delete_banner(name):
    """Remove a banner file (when it is replaced or its event is deleted)."""
    if name:
        path = os.path.join(banner_folder(), os.path.basename(name))
        if os.path.exists(path):
            os.remove(path)


# ---------------------------------------------------------------------------
# Save / delete
# ---------------------------------------------------------------------------

def save_event(form, event=None, organizer_id=None):
    """Create a new event (event=None) or update an existing one from a valid form.
    organizer_id: set when an organizer saves (they are always the organizer).
    Raises BannerError if the uploaded banner is not a real image (nothing is saved then)."""
    new_banner = None
    if form.banner.data and getattr(form.banner.data, "filename", ""):
        new_banner = save_banner(form.banner.data)

    if event is None:
        event = Event()
        db.session.add(event)

    event.title = form.title.data.strip()
    event.category_id = form.category.data
    event.department = form.department.data
    event.description = form.description.data.strip()
    event.start_at = form.start_at.data
    event.end_at = form.end_at.data
    event.registration_deadline = form.registration_deadline.data
    event.venue = form.venue.data.strip()
    event.capacity = form.capacity.data
    event.organizer_id = organizer_id if organizer_id else form.organizer.data

    if new_banner:
        old = event.banner
        event.banner = new_banner
        db.session.commit()
        delete_banner(old)                 # remove the old file only after the save worked
    else:
        db.session.commit()
    return event


def delete_event(event):
    """Delete an event, its registrations (cascade in models.py), its banner and ticket QR images."""
    from app.services.qr import delete_qr
    banner = event.banner
    tokens = [r.qr_token for r in event.registrations]
    db.session.delete(event)
    db.session.commit()
    delete_banner(banner)
    for token in tokens:
        delete_qr(token)
