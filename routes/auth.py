from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from extensions import db
from models import User
from forms import LoginForm, RegisterForm

auth_bp = Blueprint("auth", __name__)


def _redirect_for_role(role: str):
    """Redirect authenticated user to their role-specific dashboard."""
    if role == "admin":
        return redirect(url_for("admin.dashboard"))
    if role == "mechanic":
        return redirect(url_for("mechanic.dashboard"))
    return redirect(url_for("customer.dashboard"))


@auth_bp.route("/auth/login", methods=["GET", "POST"])
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("Your account is deactivated. Please contact support.", "danger")
                return render_template("auth/login.html", form=form)
            login_user(user, remember=bool(form.remember_me.data))
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next", "")
            if next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            return _redirect_for_role(user.role)
        flash("Invalid email or password.", "danger")
    elif request.method == "POST":
        for field_errors in form.errors.values():
            for err in field_errors:
                flash(err, "danger")
    return render_template("auth/login.html", form=form)


@auth_bp.route("/auth/register", methods=["GET", "POST"])
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("An account with this email already exists.")
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html", form=form)

        # Public registration strictly enforces CUSTOMER role on the backend.
        user = User(
            full_name=form.full_name.data.strip(),
            email=email,
            phone=form.phone.data.strip(),
            address=(form.address.data or "").strip(),
            role="customer",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Account created successfully! Welcome to ApexAuto.", "success")
        return redirect(url_for("customer.dashboard"))
    elif request.method == "POST":
        for field, errors in form.errors.items():
            for err in errors:
                flash(f"{field.replace('_', ' ').title()}: {err}", "danger")
    return render_template("auth/register.html", form=form)


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")

        if not email or len(new_pw) < 6:
            flash("Please provide your registered email and a password of at least 6 characters.", "danger")
            return render_template("auth/forgot_password.html")

        if new_pw != confirm_pw:
            flash("New password and confirmation do not match.", "danger")
            return render_template("auth/forgot_password.html")

        user = User.query.filter_by(email=email).first()
        if not user or not user.is_active:
            flash("No active account found with that email address.", "danger")
            return render_template("auth/forgot_password.html")

        user.set_password(new_pw)
        db.session.commit()
        flash("Password updated successfully. You can now sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


@auth_bp.route("/auth/logout")
@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/auth/dashboard")
@auth_bp.route("/dashboard")
@login_required
def dashboard_redirect():
    return _redirect_for_role(current_user.role)
