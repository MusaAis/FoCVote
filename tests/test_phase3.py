"""Phase 3 rules and the email change."""
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from committee.testing import member
from accounts.models import User
from elections.models import Candidate, Election, Position


class Phase3Tests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = member("ADMIN", chair=True, listed=False)
        self.client.force_login(self.admin)
        now = timezone.now()
        self.election = Election.objects.create(title="E", start_time=now,
                                                end_time=now + timedelta(days=1))
        self.position = Position.objects.create(election=self.election, title="P")
        Candidate.objects.create(position=self.position, full_name="A")

    def post(self, url, data=None):
        return self.client.post(url, data or {}, secure=True)

    def open(self):
        self.post(f"/committee/elections/{self.election.pk}/open/")
        self.election.refresh_from_db()
        return self.election.status

    def test_needs_two_candidates(self):
        self.assertEqual(self.open(), "draft")

    def test_open_locks_then_close(self):
        Candidate.objects.create(position=self.position, full_name="B")
        self.assertEqual(self.open(), "open")
        for url in (f"election/{self.election.pk}/edit/", f"position/{self.position.pk}/delete/",
                    f"positions/{self.position.pk}/candidates/add/"):
            self.assertEqual(self.post("/committee/elections/" + url).status_code, 403)
        self.post(f"/committee/elections/{self.election.pk}/close/")
        self.election.refresh_from_db()
        self.assertEqual(self.election.status, "closed")

    def test_pages_and_add(self):
        for url in ("", f"{self.election.pk}/", "add/"):
            self.assertEqual(self.client.get("/committee/elections/" + url, secure=True).status_code, 200)
        self.post(f"/committee/elections/positions/{self.position.pk}/candidates/add/",
                  {"full_name": "B"})
        self.assertEqual(self.position.candidates.count(), 2)

    def test_voter_is_refused(self):
        voter = User.objects.create_user("V1", "v@example.com", "test-Pass-482", is_active=True)
        self.client.force_login(voter)
        self.assertEqual(self.client.get("/committee/elections/", secure=True).status_code, 403)

    def test_email_change_needs_code(self):
        self.post("/profile/email/", {"email": "new@example.com", "password": "test-Pass-482"})
        self.assertEqual(mail.outbox[0].to, ["new@example.com"])
        code = mail.outbox[0].body.split("is ")[1][:6]
        self.post("/profile/email/confirm/", {"code": code})
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, "new@example.com")
