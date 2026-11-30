"""
Production settings for PythonAnywhere (ONE free web app serving both questions).

Selected from the WSGI file with:
    os.environ["DJANGO_SETTINGS_MODULE"] = "exam_hub.settings_production"

Required environment variables (set in the WSGI file, never committed to Git):
    DJANGO_SECRET_KEY      - long random string
    DJANGO_ALLOWED_HOSTS   - e.g. yourusername.pythonanywhere.com  (comma separated)
"""
import os

from .settings import *  # noqa: F401,F403

DEBUG = False

# Fails loudly with KeyError if the secret is missing - no hardcoded production secret.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = ["https://" + h for h in ALLOWED_HOSTS]

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# PythonAnywhere serves these two URL prefixes directly from disk (Web tab -> Static files).
STATIC_ROOT = BASE_DIR / "staticfiles"  # noqa: F405
MEDIA_ROOT = BASE_DIR / "media"  # noqa: F405
