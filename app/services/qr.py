"""
QR codes for tickets.

Every registration has a secret qr_token (random text). The QR image only contains
that token. When an organizer scans it, /api/scan looks the token up in the database.
Because the token is random and long, nobody can guess another student's ticket.
"""
import os
import secrets

import qrcode
from flask import current_app


def new_token():
    """22 random URL-safe characters (16 random bytes) from the secrets module,
    which is made for passwords and tokens (the normal random module is not)."""
    return secrets.token_urlsafe(16)


def qr_path(token):
    folder = current_app.config["QR_FOLDER"]
    os.makedirs(folder, exist_ok=True)            # static/qr/ is not in git, so create it when needed
    return os.path.join(folder, f"{token}.png")


def make_qr(token):
    """Create static/qr/<token>.png if it doesn't exist yet. Returns the file name."""
    path = qr_path(token)
    if not os.path.exists(path):
        img = qrcode.make(token, box_size=10, border=2)    # black squares on white
        img.save(path)
    return os.path.basename(path)


def delete_qr(token):
    """Remove the QR image (when a registration is cancelled or its event deleted)."""
    if token:
        path = os.path.join(current_app.config["QR_FOLDER"], f"{token}.png")
        if os.path.exists(path):
            os.remove(path)
