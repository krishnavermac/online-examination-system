import re
import click
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask.cli import with_appcontext
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from models import User, db

bp = Blueprint("auth", __name__)


def dashboard():
    return redirect(url_for(f"{current_user.role}.dashboard"))


def find_user(email):
    return User.query.filter(db.func.lower(User.email) == email).first()


def valid(email, password):
    return (
        len(email) <= 120
        and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        and 8 <= len(password) <= 128
    )


def insert_user(email, password, role):
    user = User(email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


@bp.route("/", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return dashboard()
    if request.method == "POST":
        user = find_user(request.form.get("email", "").strip().lower())
        if user and user.check_password(request.form.get("password", "")):
            session.clear()
            login_user(user)
            return dashboard()
        flash("Check your email and password, then try again.", "error")
    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return dashboard()
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not valid(email, password):
            flash("Use a valid email and a password of 8 to 128 characters.", "error")
        elif find_user(email):
            flash("This email is already registered. Sign in instead.", "error")
        else:
            try:
                user = insert_user(email, password, "student")
            except IntegrityError:
                db.session.rollback()
                flash("This email is already registered.", "error")
            else:
                session.clear()
                login_user(user)
                return dashboard()
    return render_template("register.html")


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect("/")


@click.command("create-admin")
@click.argument("email")
@click.password_option()
@with_appcontext
def create_admin(email, password):
    """Create a new admin from a trusted terminal."""
    email = email.strip().lower()
    if not valid(email, password) or find_user(email):
        raise click.ClickException(
            "Use a new email and a password of 8 to 128 characters."
        )
    insert_user(email, password, "admin")
    click.echo("Admin created.")
