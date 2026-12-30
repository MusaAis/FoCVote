"""Election setup, account groups and the vote button."""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from accounts.models import User, VoterList
from committee.models import CommitteeMember
from elections.models import Candidate, Election


class UsabilityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.chair = User.objects.create_user("CHAIR", "c@example.com", "test-Pass-482",
                                              is_active=True)
        CommitteeMember.objects.create(user=self.chair, is_chair=True, appointed_by=self.chair, appointed_at=timezone.now())
        self.client.force_login(self.chair)

    def test_add_election_with_candidates(self):
        now = timezone.localtime()
        data = {"title": "New", "start_time": now.strftime("%Y-%m-%dT%H:%M"),
                "end_time": (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"),
                "c-TOTAL_FORMS": "3", "c-INITIAL_FORMS": "0",
                "c-0-position": "President", "c-0-full_name": "Ann",
                "c-1-position": "president", "c-1-full_name": "Ben"}
        self.client.post("/committee/elections/add/", data, secure=True)
        election = Election.objects.get(title="New")
        self.assertEqual(election.positions.count(), 1)
        self.assertEqual(Candidate.objects.count(), 2)
        page = self.client.get(f"/committee/elections/{election.pk}/", secure=True)
        self.assertContains(page, "1 position, 2 candidates")

    def test_vote_button_only_for_listed_voters(self):
        now = timezone.now()
        Election.objects.create(title="E", status="open", start_time=now,
                                end_time=now + timedelta(days=1))
        self.assertNotContains(self.client.get("/vote/", secure=True), "Vote now")
        VoterList.objects.create(reg_no="CHAIR", full_name="C", level="300")
        self.assertContains(self.client.get("/vote/", secure=True), "Vote now")

    def test_account_groups(self):
        for show in ("voters", "committee", "agents", "old"):
            page = self.client.get(f"/committee/users/?show={show}", secure=True)
            self.assertEqual(page.status_code, 200)
