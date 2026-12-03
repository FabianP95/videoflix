from django.apps import AppConfig


class UserAuthAppConfig(AppConfig):
    """App config of the user authentication app."""

    name = "user_auth_app"

    def ready(self):
        """Import the signals so the receivers get registered."""
        from . import signals  # noqa: F401  # import for side effects (signal registration)
