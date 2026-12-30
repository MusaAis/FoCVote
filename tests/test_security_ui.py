"""Phase 6 and 7 rules."""
from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts import services
from accounts.models import User
from elections.models import Election


class Phase67Tests(TestCase):
    def setUp(self):
        cache.clear()

    def login(self, role):
        user = User.objects.create_user(role, f"{role}@example.com", "test-Pass-482",
                                        role=role, is_active=True)
        self.client.force_login(user)

    def status(self, path, **headers):
        return self.client.get(path, secure=True, **headers).status_code

    def test_wrong_roles_are_refused(self):
        admin_pages = ["/committee/voters/", "/committee/voters/upload/", "/committee/users/",
                       "/committee/agents/", "/committee/elections/", "/committee/elections/add/",
                       "/committee/audit/"]
        for path in admin_pages + ["/committee/turnout/", "/vote/"]:
            self.assertEqual(self.status(path), 302, path)  # visitors go to login
        self.login("voter")
        for path in admin_pages + ["/committee/turnout/"]:
            self.assertEqual(self.status(path), 403, path)
        self.login("observer")
        for path in admin_pages + ["/vote/"]:
            self.assertEqual(self.status(path), 403, path)

    @override_settings(ORIGIN_SECRET="s3cret")
    def test_only_the_proxy_gets_in(self):
        self.assertEqual(self.status("/login/"), 403)
        self.assertEqual(self.status("/login/", HTTP_X_ORIGIN_SECRET="wrong"), 403)
        self.assertEqual(self.status("/login/", HTTP_X_ORIGIN_SECRET="s3cret"), 200)

    def test_rate_limit_resets_in_the_next_window(self):
        with patch("accounts.services.time.time", return_value=0):
            self.assertEqual([services.allow("k", 1), services.allow("k", 1)], [True, False])
        with patch("accounts.services.time.time", return_value=600):
            self.assertTrue(services.allow("k", 1))

    def test_one_address_cannot_guess_forever(self):
        for number in range(services.IP_FAILURES):
            services.record_failure(f"R{number}", "1.2.3.4")
        self.assertTrue(services.is_locked("NEW", "1.2.3.4"))
        self.assertFalse(services.is_locked("NEW", "5.6.7.8"))

    def test_mail_failure_does_not_crash(self):
        user = User.objects.create_user("P1", "p@example.com")
        with patch("accounts.services.send_mail", side_effect=OSError), self.assertLogs("accounts"):
            self.assertFalse(services.send_code(user, "signup"))

    def test_ended_election_and_missing_page(self):
        now = timezone.now()
        Election.objects.create(title="Old", status="open", start_time=now - timedelta(days=2),
                                end_time=now - timedelta(days=1))
        self.login("voter")
        self.assertContains(self.client.get("/vote/", secure=True), "Voting has ended")
        self.assertContains(self.client.get("/nope/", secure=True), "Page not found", status_code=404)
