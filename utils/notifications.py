from extensions import db
from models import Notification, User


def notify_user(user_id: int, title: str, message: str, notif_type: str = "info", link_url: str = "") -> None:
    """Create a notification for a specific user."""
    notif = Notification(
        user_id=user_id,
        title=title[:120],
        message=message[:255],
        notif_type=notif_type,
        link_url=link_url[:255],
    )
    db.session.add(notif)


def notify_admins(title: str, message: str, notif_type: str = "info", link_url: str = "") -> None:
    """Create a notification for all active admin users."""
    admins = User.query.filter_by(role="admin", is_active=True).all()
    for admin in admins:
        notify_user(admin.id, title, message, notif_type=notif_type, link_url=link_url)
