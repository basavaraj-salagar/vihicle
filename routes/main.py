from flask import Blueprint, render_template, request, flash, redirect, url_for, send_from_directory, current_app
from models import Service, Review, User, GalleryVehicle
from utils.notifications import notify_admins
from extensions import db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    services = Service.query.filter_by(is_active=True).order_by(Service.id.asc()).all()
    reviews = Review.query.filter_by(is_approved=True).order_by(Review.created_at.desc()).limit(6).all()
    return render_template("public/index.html", services=services, reviews=reviews)


@main_bp.route("/about")
def about():
    return render_template("public/about.html")


@main_bp.route("/services")
def services():
    all_services = Service.query.filter_by(is_active=True).order_by(Service.category.asc()).all()
    return render_template("public/services.html", services=all_services)


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        if not name or not email or not subject:
            flash("Please fill out all required contact fields.", "danger")
        else:
            notify_admins(
                title=f"Contact Inquiry: {subject[:60]}",
                message=f"From {name} ({email})",
                notif_type="info",
                link_url="/admin/dashboard",
            )
            db.session.commit()
            flash("Thank you! Your inquiry has been received by our service desk.", "success")
            return redirect(url_for("main.contact"))
    return render_template("public/contact.html")


@main_bp.route("/help")
def help_page():
    return render_template("public/help.html")


@main_bp.route("/favicon.ico")
def favicon():
    return ("", 204)


@main_bp.route("/uploads/<path:filename>")
def uploaded_file(filename):
    """Serve uploaded vehicle/damage images."""
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
