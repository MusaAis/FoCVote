"""Phase 1 tests: home page, seed data and the secrecy rules."""
import os
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase

from accounts.models import User, VoterList
from elections.models import Candidate, Election, Position
from voting.models import Ballot, BallotChoice, VoteStatus


class FoundationTests(TestCase):
    """Checks that the base of the project works."""

    def seed(self):
        """Run seed_demo with a throwaway password."""
        with patch.dict(os.environ, {"DEMO_PASSWORD": "test-only-Pass-482"}):
            call_command("seed_demo", verbosity=0)

    def test_home_page_opens(self):
        """The home page loads."""
        self.assertContains(self.client.get("/", secure=True), "FoCVote")

    def test_seed_is_repeatable(self):
        """Running twice does not duplicate data."""
        self.seed()
        self.seed()
        counts = [m.objects.count() for m in (User, VoterList, Election, Position, Candidate)]
        self.assertEqual(counts, [2, 30, 1, 3, 7])

    def test_second_vote_status_is_rejected(self):
        """The database allows one VoteStatus per user per election."""
        self.seed()
        user, election = User.objects.first(), Election.objects.get()
        VoteStatus.objects.create(user=user, election=election)
        with self.assertRaises(IntegrityError):
            VoteStatus.objects.create(user=user, election=election)

    def test_ballots_have_no_user_link(self):
        """Secrecy rule: no ballot field points to a user."""
        for model in (Ballot, BallotChoice):
            related = [f.related_model for f in model._meta.get_fields()]
            self.assertNotIn(User, related)
