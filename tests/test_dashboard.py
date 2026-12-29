"""The voter sees open elections only."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from elections.models import Election


class DashboardTests(TestCase):
    def test_shows_open_not_draft(self):
        now = timezone.now()
        for title, status in (("Now open", "open"), ("Still draft", "draft")):
            Election.objects.create(title=title, status=status, start_time=now,
                                    end_time=now + timedelta(days=1))
        voter = User.objects.create_user("V1", "v@example.com", "test-Pass-482", is_active=True)
        self.client.force_login(voter)
        page = self.client.get("/vote/", secure=True)
        self.assertContains(page, "Now open")
        self.assertNotContains(page, "Still draft")
