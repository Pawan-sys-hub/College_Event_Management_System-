"""
The application factory: create_app() builds and returns the Flask app.

Steps:
  1. load settings from config.py (which reads .env)
  2. connect the extensions (database, migrations, login, CSRF)
  3. register the blueprints (groups of routes)
  4. add template helpers, error pages and CLI commands
"""
from flask import Flask, render_template

from config import Config
from app.extensions import csrf, db, login_manager, migrate


def create_app(config_class=Config):
    app = Flask(__name__)          # templates in app/templates, static files in app/static
    app.config.from_object(config_class)

    # ----- 2. extensions -----
    from app import models  # noqa: F401  (Flask-Migrate must see every model to create the tables)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # ----- 3. blueprints -----
    from app.blueprints.public import bp as public_bp
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.student import bp as student_bp
    from app.blueprints.organizer import bp as organizer_bp
    from app.blueprints.admin import bp as admin_bp
    from app.blueprints.api import bp as api_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(organizer_bp)     # URLs start with /organizer
    app.register_blueprint(admin_bp)         # URLs start with /admin
    app.register_blueprint(api_bp)           # URLs start with /api (JSON for JavaScript)

    # ----- 4. helpers, errors, commands -----
    from app.template_helpers import register_template_helpers
    register_template_helpers(app)

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()      # undo any half-finished database changes of the failed request
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def too_large(error):
        """The upload is bigger than MAX_CONTENT_LENGTH (config.py)."""
        from flask import flash, redirect, request
        flash("That file is too big. Banners must be smaller than 2 MB.", "error")
        return redirect(request.url)

    register_commands(app)
    return app


def register_commands(app):
    """Extra terminal commands, run with:  flask --app run <command>"""

    @app.cli.command("check-db")
    def check_db():
        """Test the MySQL connection (prints no passwords)."""
        from sqlalchemy import text
        try:
            with db.engine.connect() as conn:
                version = conn.execute(text("SELECT VERSION()")).scalar()
                name = conn.execute(text("SELECT DATABASE()")).scalar()
            print(f"OK: connected to database '{name}' on MySQL/MariaDB {version}")
        except Exception as error:   # show the reason, e.g. wrong password or server not running
            print("FAILED to connect:", error.__class__.__name__, "-", str(error).split("\n")[0])

    @app.cli.command("create-admin")
    def create_admin():
        """Create the first admin from ADMIN_NAME / ADMIN_EMAIL / ADMIN_PASSWORD in .env.
        The password is never printed or written anywhere except as a hash."""
        import os
        from app.models import User
        from app.services.passwords import strength_message

        name = os.getenv("ADMIN_NAME", "").strip()
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        if not (name and email and password):
            print("Set ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD in .env first (see .env.example).")
            raise SystemExit(1)
        problem = strength_message(password)
        if problem:
            print("ADMIN_PASSWORD is too weak. " + problem)
            raise SystemExit(1)

        existing = db.session.scalar(db.select(User).filter_by(email=email))
        if existing:
            print(f"An account with {email} already exists (role: {existing.role}). Nothing changed.")
            return
        admin = User(name=name, email=email, role="admin", department="Administration")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        print(f"Admin account created for {email}.")
