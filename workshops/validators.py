import os

from django.core.exceptions import ValidationError
from PIL import Image

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}  # real formats detected by Pillow
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB


def validate_image_file(upload):
    """
    Three checks for uploaded images:
      1. extension is .jpg/.jpeg/.png/.webp
      2. size is at most 2 MB
      3. the content really is an image (Pillow opens it and reports an allowed format),
         so a renamed text/PDF file is rejected.
    """
    # An already-saved file (unchanged on an edit form) does not need re-checking.
    if getattr(upload, "_committed", False):
        return

    extension = os.path.splitext(upload.name)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError("Unsupported file type. Please upload a JPG, JPEG, PNG or WEBP image.")

    if upload.size > MAX_UPLOAD_BYTES:
        size_mb = upload.size / (1024 * 1024)
        raise ValidationError(f"Image is too large ({size_mb:.1f} MB). The maximum allowed size is 2 MB.")

    try:
        upload.seek(0)
        with Image.open(upload) as img:
            img.verify()
            detected = img.format
    except Exception:
        raise ValidationError("This file is not a valid image. Please upload a real JPG, PNG or WEBP picture.")
    finally:
        upload.seek(0)

    if detected not in ALLOWED_FORMATS:
        raise ValidationError("Unsupported image format. Please upload a JPG, PNG or WEBP image.")
