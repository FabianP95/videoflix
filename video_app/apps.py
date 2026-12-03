from django.apps import AppConfig


class VideoAppConfig(AppConfig):
    """App config of the video app."""

    name = "video_app"

    def ready(self):
        """Import the signals so the receivers get registered."""
        from . import signals  # noqa: F401  # import for side effects (signal registration)
