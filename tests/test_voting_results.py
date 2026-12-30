"""Phase 4 and 5 rules."""
from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase
from django.utils import timezone

from committee.testing import member
from accounts.models import User, VoterList
from elections.models import Candidate, Election, Position
from results.models import AuditLog
from results.services import log, tally
from voting.models import Ballot, VoteStatus
from voting.services import cast_vote


class VoteTests(TestCase):
    def setUp(self):
        cache.clear()
        now = timezone.now()
        self.e = Election.objects.create(title="E", status="open", start_time=now,
                                         end_time=now + timedelta(days=1))
        self.p = Position.objects.create(election=self.e, title="P")
        self.a = Candidate.objects.create(position=self.p, full_name="Ann")
        Candidate.objects.create(position=self.p, full_name="Ben")
        VoterList.objects.create(reg_no="V1", full_name="V", level="300")
        self.voter = User.objects.create_user("V1", "v@example.com", "test-Pass-482", is_active=True)

    def url(self, path):
        return self.client.get(path, secure=True)

    def test_vote_once_through_pages(self):
        self.client.force_login(self.voter)
        self.assertContains(self.url(f"/vote/{self.e.pk}/"), "Abstain")
        data = {f"p{self.p.pk}": self.a.pk}
        for step in ("review", "confirm", "confirm"):
            self.client.post(f"/vote/{self.e.pk}/", {**data, "step": step}, secure=True)
        self.assertEqual((Ballot.objects.count(), VoteStatus.objects.count()), (1, 1))

    def test_constraint_rolls_back_a_race(self):
        cast_vote(self.voter, self.e.pk, {})
        with patch("voting.services.check_can_vote"), self.assertRaises(ValidationError):
            cast_vote(self.voter, self.e.pk, {})
        self.assertEqual(Ballot.objects.count(), 1)

    def test_closed_election_refuses(self):
        Election.objects.update(status="closed")
        with self.assertRaises(ValidationError):
            cast_vote(self.voter, self.e.pk, {})

    def test_counts_hidden_then_tallied_and_published(self):
        cast_vote(self.voter, self.e.pk, {self.p.pk: self.a.pk})
        self.e.refresh_from_db()
        with self.assertRaises(ValueError):
            tally(self.e)
        admin = member("ADMIN", chair=True, listed=False)
        self.client.force_login(admin)
        self.assertEqual(self.url(f"/results/{self.e.pk}/").status_code, 403)
        self.client.post(f"/committee/elections/{self.e.pk}/close/", secure=True)
        self.client.post(f"/results/{self.e.pk}/publish/", secure=True)
        self.e.refresh_from_db()
        self.assertEqual(tally(self.e), [("P", "Ann", 1), ("P", "Ben", 0), ("P", "Abstain", 0)])
        self.assertContains(self.url(f"/results/{self.e.pk}/csv/"), "Ann,1")
        self.assertTrue(AuditLog.objects.filter(action="publish").exists())
        self.assertContains(self.url("/committee/audit/"), "poll close")

    def test_junk_ip_header_is_not_stored(self):
        request = RequestFactory().get("/", HTTP_X_VERCEL_FORWARDED_FOR="x" * 100)
        log(request, "test")
        self.assertIsNone(AuditLog.objects.get(action="test").ip_address)

    def test_old_observer_role_sees_nothing(self):
        obs = User.objects.create_user("O", "o@example.com", "test-Pass-482",
                                       role="observer", is_active=True)
        self.client.force_login(obs)
        for path in ("/committee/turnout/", "/committee/audit/", "/committee/elections/",
                     "/agent/", "/vote/"):
            self.assertEqual(self.url(path).status_code, 403)
