"""
Flask extensions, created here WITHOUT an app.
create_app() connects them to the app with ext.init_app(app).
Keeping them in their own file lets models and routes import them
without importing the whole app (avoids circular imports).
"""
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

db = SQLAlchemy()            # database access (models, queries)
migrate = Migrate()          # database migrations: flask db migrate / upgrade
login_manager = LoginManager()   # who is logged in (current_user)
csrf = CSRFProtect()         # blocks forged form posts (needs {{ csrf_token() }} in forms)

# Where Flask-Login sends people who must log in first
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to see that page."
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login calls this on every request: the session stores only the user's id,
    and this turns it back into a User (or None if that user no longer exists)."""
    from app.models import User          # imported here to avoid a circular import
    return db.session.get(User, int(user_id))
