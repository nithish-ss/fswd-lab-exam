from django.apps import AppConfig


class WorkshopsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "workshops"

    def ready(self):
        from . import signals  # noqa: F401  (registers the Profile auto-create signal)
