"""The voter sees open elections only."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.models import User, VoterList
from elections.models import Candidate, Election, Position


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


class CountdownTests(TestCase):
    """Voters see a countdown before, during and after casting their vote."""

    def setUp(self):
        now = timezone.now()
        VoterList.objects.create(reg_no="V1", full_name="V", level="300")
        self.client.force_login(User.objects.create_user(
            "V1", "v@example.com", "test-Pass-482", is_active=True))
        self.e = Election.objects.create(title="Soon", start_time=now + timedelta(days=1),
                                         end_time=now + timedelta(days=2))
        self.p = Position.objects.create(election=self.e, title="P")
        Candidate.objects.create(position=self.p, full_name="Ann")

    def page(self, path="/vote/"):
        return self.client.get(path, secure=True)

    def test_unfinished_draft_stays_hidden(self):
        self.assertNotContains(self.page(), "Soon")

    def test_countdown_before_and_after_voting(self):
        Candidate.objects.create(position=self.p, full_name="Ben")
        self.assertContains(self.page(), "Scheduled to start in")
        Election.objects.filter(pk=self.e.pk).update(status="open", start_time=timezone.now())
        self.assertContains(self.page(f"/vote/{self.e.pk}/"), "Polls close in")
        self.client.post(f"/vote/{self.e.pk}/", {"step": "confirm"}, secure=True)
        self.assertContains(self.page(), "You have voted")
        self.assertContains(self.page(), "Polls close in")
