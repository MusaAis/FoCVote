"""Who can do what, the chair rules, conflicts, the command and the data migration."""
from datetime import timedelta
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from accounts.models import User, VoterList
from agents.models import Agent
from agents.services import assign
from elections.forms import CandidateForm
from elections.models import Candidate, Election, Position
from results.models import AuditLog

from . import services
from .models import CommitteeMember
from .testing import PASSWORD, member, sysadmin, voter

ROLES = ("visitor", "voter", "agent", "member", "chair", "sysadmin")
STAFF = {"member", "chair"}
STUDENTS = {"voter", "agent", "member", "chair"}


def make_election(status="draft", title="E"):
    """An election with one position and two candidates."""
    now = timezone.now()
    election = Election.objects.create(title=title, status=status, start_time=now,
                                       end_time=now + timedelta(days=1))
    position = Position.objects.create(election=election, title="P")
    Candidate.objects.create(position=position, full_name="Ann")
    Candidate.objects.create(position=position, full_name="Ben")
    return election


class Base(TestCase):
    """Helpers."""

    def get(self, path, **kwargs):
        return self.client.get(path, secure=True, **kwargs)

    def post(self, path, data=None):
        return self.client.post(path, data or {}, secure=True)


class MatrixTests(Base):
    """Every row of the permission table, for every role."""

    def setUp(self):
        self.open = make_election("open", "Open")
        self.done = make_election("published", "Done")
        self.draft = make_election("draft", "Draft")
        self.people = {"visitor": None, "voter": voter("V1"), "agent": voter("G1"),
                       "member": member("M1"), "chair": member("C1", chair=True),
                       "sysadmin": sysadmin()}
        assign(self.open.positions.first().candidates.first(), "G1")
        self.seat = CommitteeMember.objects.get(user__reg_no="M1")

    def rows(self):
        """(path, roles allowed)."""
        position = self.draft.positions.first()
        candidate = position.candidates.first()
        system = {"sysadmin"}
        yield from ((p, system) for p in (
            "/system/", "/system/committee/", "/system/committee/history/",
            "/system/committee/appoint/", f"/system/committee/appoint/{self.people['voter'].pk}/",
            f"/system/committee/{self.seat.pk}/remove/", f"/system/committee/{self.seat.pk}/chair/",
            "/system/audit/"))
        yield from ((p, STAFF) for p in (
            "/committee/", "/committee/turnout/", "/committee/voters/",
            "/committee/voters/upload/", "/committee/voters/add/", "/committee/users/",
            "/committee/elections/", "/committee/elections/add/",
            f"/committee/elections/{self.draft.pk}/", f"/committee/elections/election/{self.draft.pk}/edit/",
            f"/committee/elections/election/{self.draft.pk}/delete/",
            f"/committee/elections/{self.draft.pk}/positions/add/",
            f"/committee/elections/positions/{position.pk}/candidates/add/",
            f"/committee/elections/candidate/{candidate.pk}/edit/", "/committee/agents/",
            f"/committee/agents/{self.open.pk}/", f"/results/{self.done.pk}/csv/"))
        yield "/committee/audit/", {"chair"}
        yield "/vote/", STUDENTS
        yield f"/results/{self.done.pk}/", STUDENTS
        yield "/agent/", {"agent"}

    def test_every_role_against_every_page(self):
        rows = list(self.rows())
        for role in ROLES:
            self.client.logout()
            if self.people[role]:
                self.client.force_login(self.people[role])
            for path, allowed in rows:
                with self.subTest(role=role, path=path):
                    status = self.get(path).status_code
                    expected = 302 if role == "visitor" else 200 if role in allowed else 403
                    self.assertEqual(status, expected)

    def test_actions_are_refused_to_the_wrong_roles(self):
        position = self.draft.positions.first()
        actions = [(f"/committee/elections/{self.draft.pk}/open/", {"chair"}),
                   (f"/committee/elections/{self.open.pk}/close/", {"chair"}),
                   (f"/results/{self.open.pk}/publish/", {"chair"}),
                   (f"/committee/agents/candidate/{position.candidates.first().pk}/assign/", STAFF),
                   (f"/committee/users/{self.people['voter'].pk}/toggle/", STAFF),
                   (f"/system/committee/{self.seat.pk}/remove/", {"sysadmin"})]
        for role in ROLES[1:]:
            self.client.force_login(self.people[role])
            for path, allowed in actions:
                if role in allowed:
                    continue
                with self.subTest(role=role, path=path):
                    self.assertEqual(self.post(path).status_code, 403)
        self.open.refresh_from_db()
        self.assertEqual(self.open.status, "open")
        self.assertIsNone(CommitteeMember.objects.get(pk=self.seat.pk).removed_at)

    def test_only_chair_moves_the_poll_and_refusals_are_logged(self):
        path = f"/committee/elections/{self.open.pk}/close/"
        self.client.force_login(self.people["member"])
        self.assertEqual(self.post(path).status_code, 403)
        self.assertEqual(AuditLog.objects.filter(action="forbidden_poll_action").count(), 1)
        self.client.force_login(self.people["chair"])
        self.post(path)
        self.post(f"/results/{self.open.pk}/publish/")
        self.open.refresh_from_db()
        self.assertEqual(self.open.status, "published")

    def test_old_addresses_redirect(self):
        for old, new in (("/manage/voters/", "/committee/voters/"),
                         ("/manage/elections/add/", "/committee/elections/add/"),
                         ("/results/turnout/", "/committee/turnout/")):
            self.assertRedirects(self.get(old), new, fetch_redirect_response=False)


class AppointmentTests(Base):
    """One chair, soft removal, self protection and the audit trail."""

    def test_new_chair_demotes_old(self):
        member("C1", chair=True)
        member("M1")
        second = CommitteeMember.objects.get(user__reg_no="M1")
        services.set_chair(sysadmin(), second.pk)
        self.assertEqual(list(services.active_members().filter(is_chair=True)), [second])

    def test_database_refuses_a_second_chair(self):
        member("C1", chair=True)
        member("M1")
        second = CommitteeMember.objects.get(user__reg_no="M1")
        second.is_chair = True
        with self.assertRaises(IntegrityError), transaction.atomic():
            second.save()

    def test_chair_stays_while_a_poll_is_unfinished(self):
        member("C1", chair=True)
        member("M1")
        seat = CommitteeMember.objects.get(user__reg_no="C1")
        election = make_election()
        for status in ("open", "closed"):
            Election.objects.filter(pk=election.pk).update(status=status)
            with self.assertRaises(ValidationError):
                services.remove(sysadmin(), seat.pk)
        services.set_chair(sysadmin(), CommitteeMember.objects.get(user__reg_no="M1").pk)
        services.remove(sysadmin(), seat.pk)  # now an ordinary member

    def test_only_sysadmin_changes_appointments(self):
        chair = member("C1", chair=True)
        seat = CommitteeMember.objects.get(user=chair)
        for action in (lambda: services.remove(chair, seat.pk),
                       lambda: services.set_chair(chair, seat.pk),
                       lambda: services.appoint(chair, voter("V1"))):
            with self.assertRaises(PermissionDenied):
                action()

    def test_removal_keeps_the_row_and_is_logged(self):
        member("M1")
        seat = CommitteeMember.objects.get()
        self.client.force_login(sysadmin())
        self.post(f"/system/committee/{seat.pk}/remove/")
        seat.refresh_from_db()
        self.assertIsNotNone(seat.removed_at)
        self.assertTrue(AuditLog.objects.filter(action="committee_removed").exists())
        with self.assertRaises(PermissionError):
            seat.delete()

    def test_appoint_and_chair_pages_log(self):
        user = voter("V1")
        self.client.force_login(sysadmin())
        self.assertContains(self.get("/system/committee/appoint/?q=student"), "V1")
        self.post(f"/system/committee/appoint/{user.pk}/")
        self.post(f"/system/committee/{CommitteeMember.objects.get().pk}/chair/")
        actions = set(AuditLog.objects.values_list("action", flat=True))
        self.assertTrue({"committee_appointed", "chair_changed"} <= actions)

    def test_sysadmin_login_is_logged_and_lands_on_system(self):
        sysadmin()
        response = self.post("/login/", {"reg_no": "root", "password": PASSWORD})
        self.assertRedirects(response, "/system/", fetch_redirect_response=False)
        self.assertTrue(AuditLog.objects.filter(action="sysadmin_login").exists())

    def test_sysadmin_is_never_a_voter_or_member(self):
        root = sysadmin()
        with self.assertRaises(ValidationError):
            services.appoint(root, root)
        VoterList.objects.create(reg_no="ROOT")  # even if somebody forces it in
        self.post("/signup/", {"reg_no": "root", "email": "new@example.com"})
        self.assertEqual(User.objects.count(), 1)
        self.client.force_login(root)
        self.assertEqual(self.post(f"/vote/{make_election('open').pk}/").status_code, 403)

    def test_committee_cannot_disable_a_member(self):
        chair = member("C1", chair=True)
        self.client.force_login(member("M1"))
        self.post(f"/committee/users/{chair.pk}/toggle/")
        chair.refresh_from_db()
        self.assertTrue(chair.is_active)


class ConflictTests(Base):
    """Committee against candidates and agents, both ways."""

    def setUp(self):
        self.election = make_election()
        self.position = self.election.positions.first()
        self.candidate = self.position.candidates.first()

    def test_candidate_or_agent_cannot_join(self):
        Candidate.objects.filter(pk=self.candidate.pk).update(reg_no="S1")
        Agent.objects.create(candidate=self.position.candidates.last(), reg_no="S2")
        for reg_no in ("S1", "S2"):
            with self.assertRaises(ValidationError):
                services.appoint(sysadmin(), voter(reg_no))
        Election.objects.update(status="published")
        services.appoint(sysadmin(), voter("S1"))

    def test_member_cannot_become_candidate_or_agent(self):
        member("M1")
        form = CandidateForm({"full_name": "M", "reg_no": "m1", "manifesto": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("reg_no", form.errors)
        with self.assertRaises(ValidationError):
            assign(self.candidate, "M1")


class CommandTests(TestCase):
    """createsysadmin."""

    def run_command(self, name, password):
        with patch("builtins.input", side_effect=[name, "root@example.com"]), patch(
                "committee.management.commands.createsysadmin.getpass",
                return_value=password):
            call_command("createsysadmin", verbosity=0)

    def test_rules(self):
        VoterList.objects.create(reg_no="CSC/1")
        with self.assertRaises(CommandError):
            self.run_command("root", "Ab1-short")
        with self.assertRaises(CommandError):
            self.run_command("csc/1", PASSWORD)
        self.run_command("Root", PASSWORD)
        self.assertEqual(User.objects.get().role, "sysadmin")
        self.assertEqual(User.objects.get().reg_no, "root")


class MigrationTests(TransactionTestCase):
    """Old administrators become members; the oldest becomes chair."""

    BEFORE = [("accounts", "0003_retire_observer_accounts"), ("committee", None)]
    AFTER = [("accounts", "0004_roles"), ("committee", "0002_admins_to_committee")]

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        executor.loader.build_graph()
        state = [t for t in targets if t[1]]
        return executor.loader.project_state(state).apps

    def tearDown(self):
        self.migrate(self.AFTER)

    def test_forwards_and_back(self):
        old = self.migrate(self.BEFORE).get_model("accounts", "User")
        for name in ("ADMIN001", "ADMIN002"):
            old.objects.create(reg_no=name, email=f"{name}@example.com", role="admin")
        with patch("builtins.print"):
            self.migrate(self.AFTER)
        self.assertEqual(set(User.objects.values_list("role", flat=True)), {"voter"})
        self.assertEqual(
            list(CommitteeMember.objects.order_by("user__reg_no").values_list(
                "is_chair", "chair_slot")), [(True, 1), (False, None)])
        old = self.migrate(self.BEFORE).get_model("accounts", "User")
        self.assertEqual(set(old.objects.values_list("role", flat=True)), {"admin"})
