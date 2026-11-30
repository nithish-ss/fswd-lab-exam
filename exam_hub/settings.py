"""
Development settings for the combined FSWD exam site (Workshop Portal + Book Exchange).

ONE Django project, TWO apps:
    workshops  ->  served under /workshops/   (Question 1: Campus Event & Workshop Portal)
    books      ->  served under /books/       (Question 2: Community Library & Book Exchange Hub)

Production (PythonAnywhere) uses exam_hub/settings_production.py, which imports everything
from here and then overrides what must differ (DEBUG, SECRET_KEY, ALLOWED_HOSTS, cookies).
"""
import os
from pathlib import Path

from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent

# Local-development key only. Production reads DJANGO_SECRET_KEY from the environment.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key-do-not-use-in-production")

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "workshops.apps.WorkshopsConfig",   # Question 1
    "books.apps.BooksConfig",           # Question 2
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "exam_hub.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Project-level templates (landing page, 404/500). Each app keeps ITS OWN templates in
        # <app>/templates/<app>/..., found through APP_DIRS, so names never clash.
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "exam_hub.wsgi.application"

# One SQLite database shared by both apps (one auth_user table = shared accounts).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# Static files. App CSS/JS live in <app>/static/<app>/... (found automatically);
# the project's own landing-page CSS is in ./static/. `collectstatic` gathers all into STATIC_ROOT.
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# User uploads. Each app saves into its own sub-folder:
#   media/workshops/profile_photos/   media/books/avatars/   media/books/covers/
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Fallbacks only. Each app passes its own login_url / next_page (see <app>/views.py and <app>/urls.py),
# so a visitor of /books/ is sent to /books/login/ and a visitor of /workshops/ to /workshops/login/.
LOGIN_URL = "landing"
LOGIN_REDIRECT_URL = "landing"
LOGOUT_REDIRECT_URL = "landing"

# Map Django message levels to the CSS classes used in templates.
MESSAGE_TAGS = {
    message_constants.DEBUG: "info",
    message_constants.INFO: "info",
    message_constants.SUCCESS: "success",
    message_constants.WARNING: "warning",
    message_constants.ERROR: "error",
}

# ISBN validation (books app): set to False to accept any well-formed 10/13 digit ISBN without checking the check digit.
ISBN_VERIFY_CHECKSUM = True
