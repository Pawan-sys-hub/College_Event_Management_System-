"""
role_required: protects a route so only some roles can open it.

    @bp.route("/admin/users")
    @role_required("admin")
    def users(): ...

- not logged in      -> sent to the login page (and back here after logging in)
- logged in, wrong role -> 403 Forbidden page
"""
from functools import wraps

from flask import abort
from flask_login import current_user

from app.extensions import login_manager


def role_required(*roles):
    def decorator(view):
        @wraps(view)                      # keeps the function name, so url_for() still works
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()    # redirect to login with ?next=
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
