import os
import click
from email_validator import validate_email, EmailNotValidError
from flask import Flask, render_template, session
from sqlalchemy import event
from sqlalchemy.engine import Engine
from config import Config
from extensions import db, login_manager, csrf
from models import User
from routes import main_bp, auth_bp, customer_bp, mechanic_bp, admin_bp
from seed import seed_database
from utils.i18n import get_lang, translate
from utils.db_sqlite import migrate_legacy_db_if_needed, ensure_sqlite_migrations, backup_sqlite_database


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    import sqlite3
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA temp_store=MEMORY")
        cursor.execute("PRAGMA cache_size=-20000")
        cursor.close()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure required directories exist
    for folder in (
        os.path.join(app.root_path, "instance"),
        app.config["UPLOAD_FOLDER"],
        app.config["VEHICLE_UPLOAD_FOLDER"],
        app.config["DAMAGE_UPLOAD_FOLDER"],
        app.config["INVOICE_FOLDER"],
    ):
        os.makedirs(folder, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(mechanic_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_i18n():
        return {
            "current_lang": "en",
            "t": lambda key, default="": translate(key, lang="en", default=default),
        }

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403, title="Access Denied", message="You do not have permission to access this resource."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, title="Page Not Found", message="The requested page could not be found."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", code=500, title="Server Error", message="An unexpected error occurred. Please try again."), 500

    with app.app_context():
        if not app.config.get("TESTING"):
            migrate_legacy_db_if_needed(app.config["LEGACY_DB_PATH"], app.config["DB_PATH"])
            ensure_sqlite_migrations(app.config["DB_PATH"])
        db.create_all()
        if not app.config.get("TESTING"):
            seed_database()

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Admin Full Name", help="Full name of the administrator.")
    @click.option("--email", prompt="Admin Email", help="Unique login email address.")
    @click.option("--phone", prompt="Phone Number", default="+1-555-0100", help="Contact phone number.")
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Administrator password (min 6 characters).",
    )
    def create_admin(name, email, phone, password):
        """Securely create an ADMIN account via Flask CLI."""
        clean_email = email.strip().lower()
        try:
            validate_email(clean_email, check_deliverability=False)
        except EmailNotValidError as exc:
            raise click.ClickException(f"Invalid email address: {exc}")

        if len(password) < 6:
            raise click.ClickException("Password must be at least 6 characters.")

        if User.query.filter_by(email=clean_email).first():
            raise click.ClickException(f"A user with email '{clean_email}' already exists.")

        admin_user = User(
            full_name=name.strip(),
            email=clean_email,
            phone=phone.strip(),
            role="admin",
            is_active=True,
        )
        admin_user.set_password(password)
        db.session.add(admin_user)
        db.session.commit()
        click.echo(f"Admin account created successfully for {admin_user.email}.")

    @app.cli.command("backup-db")
    def backup_db_command():
        """Create a safe online backup of instance/apexauto.db."""
        path = backup_sqlite_database(app.config["DB_PATH"])
        if path:
            click.echo(f"Database backup saved to: {path}")
        else:
            click.echo("No database file found to back up.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
