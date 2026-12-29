"""App settings for results."""
from django.apps import AppConfig


class ResultsConfig(AppConfig):
    """Registers the results app."""

    name = "results"

    def ready(self):
        """Connect the login signals."""
        from . import signals  # noqa: F401
