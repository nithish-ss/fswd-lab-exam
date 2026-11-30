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


# ---------------------------------------------------------------- ISBN
import re

from django.conf import settings


def clean_isbn(value):
    """'978-0-13-235088-4' -> '9780132350884' (separators removed, X upper-cased)."""
    return re.sub(r"[\s-]", "", value or "").upper()


def validate_isbn(value):
    """
    Accepts ISBN-10 or ISBN-13, with optional hyphens/spaces as separators.
    Verifies the check digit unless settings.ISBN_VERIFY_CHECKSUM is False.
    """
    raw = (value or "").strip()
    if not re.fullmatch(r"[0-9Xx\s-]+", raw):
        raise ValidationError("ISBN may only contain digits, an optional final X, spaces and hyphens.")
    digits = clean_isbn(raw)
    verify = getattr(settings, "ISBN_VERIFY_CHECKSUM", True)

    if len(digits) == 10:
        if not re.fullmatch(r"\d{9}[\dX]", digits):
            raise ValidationError("An ISBN-10 has 9 digits followed by a digit or X.")
        if verify:
            total = sum((10 - i) * (10 if ch == "X" else int(ch)) for i, ch in enumerate(digits))
            if total % 11 != 0:
                raise ValidationError("This ISBN-10 has an invalid check digit. Please re-check the number.")
    elif len(digits) == 13:
        if not digits.isdigit():
            raise ValidationError("An ISBN-13 contains digits only.")
        if verify:
            total = sum(int(ch) * (1 if i % 2 == 0 else 3) for i, ch in enumerate(digits))
            if total % 10 != 0:
                raise ValidationError("This ISBN-13 has an invalid check digit. Please re-check the number.")
    else:
        raise ValidationError("Enter a valid ISBN-10 or ISBN-13 (10 or 13 characters, hyphens allowed).")
