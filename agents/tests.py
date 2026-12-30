"""Agents: who may be one, what they see and what they can do."""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from committee.testing import member
from accounts.models import User, VoterList
from elections.models import Candidate, Election, Position

from . import services
from .models import Agent, Report, SignOff


class AgentTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.e = Election.objects.create(title="E", status="open", start_time=now,
                                         end_time=now + timedelta(days=1))
        p = Position.objects.create(election=self.e, title="P")
        self.a = Candidate.objects.create(position=p, full_name="Ann", reg_no="C1")
        self.b = Candidate.objects.create(position=p, full_name="Ben")
        for reg_no in ("V1", "V2", "C1"):
            VoterList.objects.create(reg_no=reg_no, full_name=reg_no, level="300")
        self.user = User.objects.create_user("V1", "v@example.com", "test-Pass-482", is_active=True)

    def post(self, path, data=None):
        return self.client.post(path, data or {}, secure=True)

    def get(self, path):
        return self.client.get(path, secure=True)

    def agent(self):
        services.assign(self.a, "v1")
        return Agent.objects.get()

    def close(self):
        Election.objects.filter(pk=self.e.pk).update(status="closed")

    def test_only_suitable_students_can_be_assigned(self):
        self.agent()
        for candidate, reg_no in ((self.b, "NOPE"), (self.b, "V1"), (self.b, "C1")):
            with self.assertRaises(ValidationError):
                services.assign(candidate, reg_no)
        services.assign(self.a, "V2")  # replaces, never a second agent
        self.assertEqual(list(Agent.objects.values_list("reg_no", flat=True)), ["V2"])

    def test_admin_assigns_without_a_password(self):
        self.client.force_login(member("A9", chair=True, listed=False))
        self.post(f"/committee/agents/candidate/{self.a.pk}/assign/", {"reg_no": "V2"})
        self.assertEqual(Agent.objects.get().reg_no, "V2")  # V2 has not signed up yet
        self.assertFalse(User.objects.filter(reg_no="V2").exists())
        self.assertContains(self.get(f"/committee/agents/{self.e.pk}/"), "V2")

    def test_desk_is_only_for_agents(self):
        self.client.force_login(self.user)
        self.assertEqual(self.get("/agent/").status_code, 403)
        self.agent()
        self.assertContains(self.get("/agent/"), "Polls close in")
        self.assertContains(self.get("/vote/"), "Agent desk")  # still a voter
        self.assertEqual(self.get("/committee/turnout/").status_code, 403)

    def test_count_hidden_until_close_then_signed_once(self):
        agent = self.agent()
        self.client.force_login(self.user)
        self.assertNotContains(self.get("/agent/"), "The count")
        self.assertEqual(self.get(f"/results/{self.e.pk}/").status_code, 403)
        self.post(f"/agent/{agent.pk}/sign/", {"choice": "accept"})
        self.assertFalse(SignOff.objects.exists())
        self.close()
        self.assertContains(self.get("/agent/"), "The count")
        self.assertEqual(self.get(f"/results/{self.e.pk}/").status_code, 200)
        self.post(f"/agent/{agent.pk}/sign/", {"choice": "dispute"})  # no reason
        self.assertFalse(SignOff.objects.exists())
        self.post(f"/agent/{agent.pk}/sign/", {"choice": "dispute", "reason": "Recount"})
        self.post(f"/agent/{agent.pk}/sign/", {"choice": "accept"})
        self.assertEqual(list(SignOff.objects.values_list("accepted", flat=True)), [False])
        with self.assertRaises(ValidationError):
            services.remove(agent)

    def test_report_and_reply(self):
        agent = self.agent()
        self.client.force_login(self.user)
        self.post(f"/agent/{agent.pk}/report/", {"text": "Queue at the lab"})
        self.client.force_login(member("A9", chair=True, listed=False))
        report = Report.objects.get()
        self.post(f"/committee/agents/report/{report.pk}/reply/", {"reply": "Noted"})
        self.post(f"/committee/agents/report/{report.pk}/reply/", {"reply": "Changed"})
        report.refresh_from_db()
        self.assertEqual(report.reply, "Noted")

    def test_cannot_use_another_agents_accreditation(self):
        services.assign(self.b, "V2")
        self.client.force_login(self.user)
        other = Agent.objects.get()
        self.assertEqual(self.post(f"/agent/{other.pk}/report/", {"text": "x"}).status_code, 404)
