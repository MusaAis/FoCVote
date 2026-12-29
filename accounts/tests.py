"""Phase 1 tests: home page, seed data and the secrecy rules."""
import io
import os
import re
from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts import services
from accounts.models import OTPCode, User, VoterList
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


@override_settings(SECURE_SSL_REDIRECT=False, CACHES={
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class AccountTests(TestCase):
    """Sign-up, codes, login and access rules."""

    PASSWORD = "test-only-Pass-482"

    def setUp(self):
        """One eligible student and empty limits."""
        cache.clear()
        VoterList.objects.create(reg_no="T/1", full_name="Test One", level="300")

    def last_code(self):
        """Read the code from the last test email."""
        return re.search(r"\d{6}", mail.outbox[-1].body).group()

    def test_full_sign_up_and_login(self):
        """A listed student can sign up, verify and log in."""
        self.client.post("/signup/", {"reg_no": " t/1 ", "email": "one@example.com"})
        self.client.post("/verify/", {"code": self.last_code()})
        self.client.post("/set-password/", {"new_password1": self.PASSWORD,
                                            "new_password2": self.PASSWORD})
        response = self.client.post("/login/", {"reg_no": "t/1", "password": self.PASSWORD})
        self.assertRedirects(response, "/profile/")
        self.assertEqual(self.client.get("/manage/voters/").status_code, 403)

    def test_not_on_list_and_duplicate_sign_up(self):
        """Unknown numbers and registered numbers are refused."""
        self.assertIsNone(services.register("T/9", "nine@example.com"))
        User.objects.create_user("T/1", "one@example.com", self.PASSWORD, is_active=True)
        self.assertIsNone(services.register("T/1", "other@example.com"))

    def test_code_expires(self):
        """An old code is refused."""
        user = services.register("T/1", "one@example.com")
        services.send_code(user, "signup")
        OTPCode.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertFalse(services.check_code(user, "signup", self.last_code()))

    def test_code_attempt_limit(self):
        """After 5 wrong tries even the right code fails."""
        user = services.register("T/1", "one@example.com")
        services.send_code(user, "signup")
        right = self.last_code()
        wrong = "000000" if right != "000000" else "111111"
        for _ in range(5):
            self.assertFalse(services.check_code(user, "signup", wrong))
        self.assertFalse(services.check_code(user, "signup", right))

    def test_login_lockout(self):
        """Five failures block even the right password."""
        User.objects.create_user("T/1", "one@example.com", self.PASSWORD, is_active=True)
        for _ in range(5):
            self.client.post("/login/", {"reg_no": "T/1", "password": "wrong"})
        response = self.client.post("/login/", {"reg_no": "T/1", "password": self.PASSWORD})
        self.assertContains(response, "Wait 10 minutes")

    def test_csv_rejects_bad_rows(self):
        """Duplicates and missing values are reported."""
        file = io.BytesIO(b"reg_no,full_name,level\nt/1,Dup,300\nT/2,,300\nT/3,Ok,300\n")
        rows, errors = services.read_csv(file)
        self.assertEqual((len(rows), len(errors)), (1, 2))

    def test_admin_pages_open_for_admin(self):
        """Each management page renders."""
        self.client.force_login(User.objects.create_superuser(
            "A1", "a@example.com", self.PASSWORD))
        for url in ("/manage/voters/", "/manage/voters/upload/", "/manage/voters/add/",
                    "/manage/users/", "/manage/observers/add/", "/profile/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
