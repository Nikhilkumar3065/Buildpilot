from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import AIRun, BugReport, Client, Problem, Task, TechnicalPlan, Workspace, WorkspaceMember


class ProjectReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.workspace = Workspace.objects.create(name="Report workspace")
        cls.other_workspace = Workspace.objects.create(name="Other workspace")
        users = get_user_model().objects
        cls.member = users.create_user(username="report-member")
        cls.other_member = users.create_user(username="report-outsider")
        WorkspaceMember.objects.create(workspace=cls.workspace, user=cls.member)
        WorkspaceMember.objects.create(workspace=cls.other_workspace, user=cls.other_member)
        client = Client.objects.create(workspace=cls.workspace, name="Report client")
        cls.problem = Problem.objects.create(workspace=cls.workspace, client=client, description="Report project")
        cls.plan = TechnicalPlan.objects.create(workspace=cls.workspace, problem=cls.problem, status="approved")
        cls.other_project = Problem.objects.create(
            workspace=cls.workspace, client=client, description="Another project in the same workspace",
        )
        cls.other_plan = TechnicalPlan.objects.create(
            workspace=cls.workspace, problem=cls.other_project, status="approved",
        )

    def setUp(self):
        self.client.force_login(self.member)
        self.report_url = reverse("project_report", args=[self.problem.pk])
        self.board_url = reverse("task_board", args=[self.problem.pk])

    def task(self, status="backlog", **attrs):
        fields = {"workspace": self.workspace, "technical_plan": self.plan, "title": "Example task"}
        return Task.objects.create(status=status, **(fields | attrs))

    def run_for(self, task, duration, **attrs):
        fields = {
            "workspace": self.workspace, "problem": self.problem, "run_type": "build",
            "status": "succeeded", "finished_at": timezone.now(),
        }
        return AIRun.objects.create(task=task, duration_ms=duration, **(fields | attrs))

    def test_counts_completed_tasks_and_resolved_bugs(self):
        done = self.task("done")
        self.task("needs_human_check")
        self.task("ready_ai")
        self.task("done")
        for status in ("resolved", "needs_human_check", "reported"):
            BugReport.objects.create(workspace=self.workspace, task=done, title=status, status=status)

        response = self.client.get(self.report_url)
        self.assertEqual(response.context["tasks"]["total"], 4)
        self.assertEqual(response.context["tasks"]["completed"], 2)
        self.assertEqual(response.context["bugs"], {"reported": 3, "fixed": 1})
        self.assertEqual(response.context["completion_percent"], 50)
        self.assertContains(response, "50%")
        self.assertContains(response, "Report project")
        self.assertContains(response, "Report client")
        self.assertContains(self.client.get(self.board_url), self.report_url)

    def test_send_back_history_survives_approval_and_repeated_posts(self):
        task = self.task("needs_human_check")
        historical = self.task("done", review_comment="Earlier feedback")
        self.task("sent_back")
        form = {"task_id": task.pk, "action": "send_back", "review_comment": "Correct the edge case."}
        self.client.post(self.board_url, {**form, "review_comment": ""})
        task.refresh_from_db()
        self.assertEqual(task.send_back_count, 0)
        self.client.post(self.board_url, form)
        self.client.post(self.board_url, form)
        task.refresh_from_db()
        self.assertEqual(task.send_back_count, 1)
        self.assertEqual(task.status, "sent_back")
        # The existing execution workflow returns the reworked task to human review.
        Task.objects.filter(pk=task.pk).update(status="needs_human_check")
        self.client.post(self.board_url, form)
        Task.objects.filter(pk=task.pk).update(status="needs_human_check")
        self.client.post(self.board_url, {"task_id": task.pk, "action": "approve"})
        task.refresh_from_db()
        historical.refresh_from_db()
        self.assertEqual(task.status, "done")
        self.assertEqual(task.send_back_count, 2)
        self.assertEqual(historical.send_back_count, 0)
        response = self.client.get(self.report_url)
        self.assertEqual(response.context["tasks"]["sent_back"], 3)
        self.assertEqual(response.context["tasks"]["recorded_events"], 2)

    def test_average_uses_sum_per_timed_completed_task(self):
        first = self.task("done")
        second = self.task("done")
        untimed = self.task("done")
        open_task = self.task("needs_human_check")
        self.run_for(first, 2000)
        self.run_for(first, 3000, run_type="rework")
        self.run_for(first, 1000, run_type="rework", status="failed")
        self.run_for(second, 12000)
        self.run_for(untimed, 0)
        self.run_for(untimed, 100000, finished_at=None)
        self.run_for(open_task, 90000)
        bug = BugReport.objects.create(workspace=self.workspace, task=first, title="Unrelated bug time")
        self.run_for(first, 50000, run_type="bug", bug=bug)
        self.run_for(first, 50000, run_type="rework", bug=bug)

        response = self.client.get(self.report_url)
        self.assertEqual(response.context["average_seconds"], 9)
        self.assertEqual(response.context["timed_tasks"], 2)
        self.assertContains(response, "Average AI execution time per completed task")

    def test_empty_project_and_unrecorded_execution(self):
        response = self.client.get(self.report_url)
        self.assertEqual(response.context["tasks"]["total"], 0)
        self.assertEqual(response.context["bugs"], {"reported": 0, "fixed": 0})
        self.assertContains(response, "0%")
        self.assertContains(response, "Not recorded")
        self.task("done")
        self.assertContains(self.client.get(self.report_url), "Not recorded")

    def test_anonymous_and_cross_workspace_access_are_rejected(self):
        self.client.force_login(self.other_member)
        self.assertEqual(self.client.get(self.report_url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.report_url).status_code, 302)

    def test_unrelated_projects_and_workspaces_are_excluded(self):
        done = self.task("done")
        other = self.task("done", technical_plan=self.other_plan, send_back_count=8)
        mismatched = self.task("done", workspace=self.other_workspace, send_back_count=4)
        self.run_for(done, 2000)
        self.run_for(done, 10000, problem=self.other_project)
        self.run_for(done, 10000, workspace=self.other_workspace)
        self.run_for(other, 10000)
        self.run_for(mismatched, 10000)
        for task, workspace in ((other, self.workspace), (done, self.other_workspace), (mismatched, self.workspace)):
            BugReport.objects.create(workspace=workspace, task=task, title="Other bug", status="resolved")

        response = self.client.get(self.report_url)
        self.assertEqual(response.context["tasks"], {
            "total": 1, "completed": 1, "sent_back": 0, "recorded_events": 0,
        })
        self.assertEqual(response.context["bugs"], {"reported": 0, "fixed": 0})
        self.assertEqual(response.context["average_seconds"], 2)
