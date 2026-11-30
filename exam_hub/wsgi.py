"""
WSGI config for the combined exam_hub project.

On PythonAnywhere the server-side WSGI file (/var/www/<user>_pythonanywhere_com_wsgi.py) sets
DJANGO_SETTINGS_MODULE=exam_hub.settings_production. Locally this file defaults to development settings.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "exam_hub.settings")

application = get_wsgi_application()
