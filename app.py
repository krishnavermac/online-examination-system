import os
import sqlite3

from flask import Flask, render_template, request, url_for
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine

import admin
import auth
import student
from config import Config
from models import User, db


@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, _):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    db.init_app(app)
    CSRFProtect(app)
    manager = LoginManager(app)
    manager.login_view = "auth.login"
    manager.login_message = "Sign in to continue."

    @manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    for module in (auth, admin, student):
        app.register_blueprint(module.bp)

    @app.context_processor
    def context():
        role = current_user.role if current_user.is_authenticated else None
        display = (
            current_user.email.split("@")[0].split(".")[0].capitalize() if role else ""
        )
        return dict(
            role=role,
            display=display,
            home=url_for(f"{role}.dashboard") if role in ("admin", "student") else "/",
        )

    @app.after_request
    def headers(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    def error_page(error):
        return render_template("error.html", code=error.code), error.code

    for code in (400, 403, 404, 409, 413):
        app.register_error_handler(code, error_page)

    @app.cli.command("seed")
    def seed():
        """Add sample exams without creating user accounts."""
        from create_exams import seed_exams

        print(f"Added {seed_exams()} exams.")

    app.cli.add_command(auth.create_admin)
    with app.app_context():
        db.create_all()
    return app


if __name__ == "__main__":
    create_app().run(port=int(os.getenv("PORT", "8000")))
