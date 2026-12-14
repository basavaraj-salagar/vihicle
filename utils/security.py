from functools import wraps
import os
import uuid
from flask import abort, current_app
from flask_login import current_user
from werkzeug.utils import secure_filename


def role_required(*roles):
    """Restrict route access to authenticated users with one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def allowed_image_file(filename):
    """Validate allowed image file extensions."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]


def save_uploaded_image(file_storage, subfolder):
    """Validate and securely save an uploaded image, returning relative path or None."""
    if not file_storage or not file_storage.filename:
        return None
    if not allowed_image_file(file_storage.filename):
        raise ValueError("Invalid file type. Allowed formats: PNG, JPG, JPEG, WEBP.")

    # Verify image content with Pillow to prevent spoofed extensions
    from PIL import Image
    try:
        file_storage.stream.seek(0)
        img = Image.open(file_storage.stream)
        img.verify()
        file_storage.stream.seek(0)
    except Exception:
        raise ValueError("Uploaded file is not a valid image.")

    safe_name = secure_filename(file_storage.filename)
    ext = safe_name.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"

    target_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(target_dir, exist_ok=True)
    file_path = os.path.join(target_dir, unique_name)
    file_storage.save(file_path)
    return f"{subfolder}/{unique_name}"
