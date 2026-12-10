from time import sleep as real_sleep
from unittest.mock import call, patch

from django.contrib.auth import get_user_model
from django.test import Client as DjangoClient, TestCase, override_settings
from django.urls import reverse

from .ai_service import AIProviderError, MODEL_NAME, get_ai_response
from .models import AIRun, BugReport, Client, LessonUse, Problem, Task, TechnicalPlan, Workspace, WorkspaceMember
from .run_log import observe_run, select_run_lessons, stage_project_lessons
from .skill_service import get_project_skill, save_bug_lesson
from .test_ai_errors import provider_response


def successful_reply():
    return provider_response(200, {"choices": [{"message": {"role": "assistant", "content": "Reviewed."}}]})


@patch("core.ai_service.GEMINI_API_KEY", "fixture-key")
@patch("core.github_service.GITHUB_OWNER", "demo")
@patch("core.github_service.GITHUB_REPO", "output")
class LessonUsageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.workspace = Workspace.objects.create(name="Lesson workspace")
        users = get_user_model().objects
        cls.member = users.create_user(username="lesson-member")
        cls.outsider = users.create_user(username="lesson-outsider")
        other_workspace = Workspace.objects.create(name="Other workspace")
        WorkspaceMember.objects.create(workspace=cls.workspace, user=cls.member)
        WorkspaceMember.objects.create(workspace=other_workspace, user=cls.outsider)
        client = Client.objects.create(workspace=cls.workspace, name="Lesson client")
        cls.problem = Problem.objects.create(workspace=cls.workspace, client=client, description="Lesson project")
        cls.other_problem = Problem.objects.create(workspace=cls.workspace, client=client, description="Other project")
        plan = TechnicalPlan.objects.create(workspace=cls.workspace, problem=cls.problem, status="approved")
        other_plan = TechnicalPlan.objects.create(workspace=cls.workspace, problem=cls.other_problem, status="approved")
        cls.task = Task.objects.create(
            workspace=cls.workspace, technical_plan=plan, title="Lesson task", status="ready_ai",
            ai_branch="ai/task-lesson", pull_request_url="https://github.com/demo/output/pull/10",
        )
        cls.other_task = Task.objects.create(workspace=cls.workspace, technical_plan=other_plan, title="Other task")
        cls.bug = BugReport.objects.create(
            workspace=cls.workspace, task=cls.task, title="Prevent blank input",
            status="needs_human_check", lesson="Validate blank input.",
            ai_branch="ai/bug-lesson", pull_request_url="https://github.com/demo/output/pull/11",
        )

    def setUp(self):
        self.client.force_login(self.member)
        self.skill_url = reverse("project_skill", args=[self.problem.pk])
        self.approve_url = reverse("review_bug_fix", args=[self.problem.pk, self.bug.pk])

    def approve(self):
        with patch("core.views.get_pull_request_changes", return_value={
            "head_sha": "a" * 40, "merged": True,
            "files": [{"filename": "tests.py", "status": "modified", "patch": "+    self.assertFalse(value)"}],
        }), patch("core.views.bug_ci_status", return_value="Passed"):
            self.client.post(self.approve_url, {"action": "approve"})
        self.bug.refresh_from_db()
        self.assertEqual(self.bug.status, "resolved")
        return get_project_skill(self.workspace, self.problem)

    def edit(self, skill, content):
        self.client.post(self.skill_url, {"content": content, "version": skill.updated_at.isoformat()})
        skill.refresh_from_db()

    @override_settings(BUILDPILOT_RETRY_DEMO=True)
    @patch("core.execution.run_ai_build")
    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.sleep", wraps=real_sleep)
    def test_retry_exhaustion_stops_after_two_waits_and_restores_task(self, sleep, post, build):
        self.approve()
        self.member.is_staff = True
        self.member.save(update_fields=["is_staff"])
        self.assertContains(self.client.get(reverse("task_board", args=[self.problem.pk])),
                            "Demonstrate Retry Exhaustion")
        response = self.client.post(
            reverse("run_ai_task", args=[self.problem.pk, self.task.pk]),
            {"retry_demo": "exhaustion"},
        )
        self.assertRedirects(response, reverse("run_history", args=[self.problem.pk]))
        run = AIRun.objects.get(run_type="retry_demo")
        attempts = list(run.steps.filter(name="Gemini completion").order_by("pk"))
        selection = run.steps.get(name="Project lesson selection")
        self.assertLess(selection.pk, attempts[0].pk)
        self.assertLessEqual(selection.outputs["selected_at"], attempts[0].outputs["attempt_started_at"])
        self.assertEqual([step.outputs["attempt"] for step in attempts], [1, 2, 3])
        self.assertTrue(all(step.outputs["simulated_failure"] for step in attempts))
        self.assertEqual([step.outputs["http_status"] for step in attempts], [503, 503, 503])
        self.assertEqual(sleep.call_args_list, [call(2), call(4)])
        self.assertGreaterEqual(attempts[0].outputs["retry_wait_seconds"], 1.9)
        self.assertGreaterEqual(attempts[1].outputs["retry_wait_seconds"], 3.9)
        self.assertEqual(run.status, "failed")
        self.assertIn("Retry limit reached", run.limit_reason)
        self.assertFalse(run.lesson_uses.exists())
        self.assertFalse(run.used_lessons)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "ready_ai")
        post.assert_not_called()
        build.assert_not_called()
        detail = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
        self.assertContains(detail, "Retry limit reached")
        self.assertContains(detail, "Delivery unconfirmed")

    def test_selection_ranks_three_project_lessons_and_logs_reasons(self):
        self.approve()
        for title, lesson in (
            ("Username boundary", "Validate username length."),
            ("Username length validation", "Validate username length before saving."),
            ("Username", "Reject invalid username."),
            ("Date parsing", "Parse timestamps."),
        ):
            bug = BugReport.objects.create(
                workspace=self.workspace, task=self.task, status="resolved", title=title, lesson=lesson,
            )
            save_bug_lesson(bug)
        with observe_run(self.problem, self.task, "build", "", MODEL_NAME) as run:
            selected = select_run_lessons(self.problem, "Validate username length before saving")
            step = run.steps.get(name="Project lesson selection")
            rows = step.outputs["lessons"]
            self.assertEqual([row["rank"] for row in rows], [1, 2, 3])
            self.assertEqual(rows[0]["title"], "Username length validation")
            self.assertIn("username", rows[0]["reason"])
            self.assertEqual(selected, select_run_lessons(self.problem, "Validate username length before saving"))
            self.assertEqual(select_run_lessons(self.problem, "timestamps").count("Lesson Learned"), 1)
            self.assertEqual(select_run_lessons(self.other_problem, "username length"), "")
            self.assertEqual(select_run_lessons(self.problem, "unrelated"), "")

    def test_approval_persists_stable_marker_and_starts_at_zero(self):
        skill = self.approve()
        original = skill.content
        self.approve()
        skill.refresh_from_db()
        self.assertEqual(skill.content, original)
        self.assertEqual(original.count(f"<!-- bug-lesson-{self.bug.pk} -->"), 1)
        self.assertIsNotNone(self.bug.resolved_at)
        page = self.client.get(self.skill_url)
        self.assertContains(page, '<strong class="lesson-count">0</strong>', html=True)
        self.assertContains(page, "Lesson Use Count")
        self.assertContains(page, "This lesson has never been supplied.")
        self.assertContains(page, "Validate blank input.")
        self.assertEqual(page.context["tracked_lessons"][0]["bug"].pk, self.bug.pk)
        download = reverse("download_project_skill", args=[self.problem.pk])
        self.assertContains(self.client.get(download), self.bug.lesson)
        self.assertFalse(LessonUse.objects.exists())

    @patch("core.ai_service.sleep")
    @patch("core.ai_service.requests.post")
    def test_successful_retry_and_multiple_requests_count_once(self, post, sleep):
        skill = self.approve()
        post.side_effect = [provider_response(503), successful_reply(), successful_reply()]
        messages = [{"role": "user", "content": skill.content}]
        with observe_run(self.problem, self.task, "build", self.task.ai_branch, MODEL_NAME) as run:
            stage_project_lessons(skill.content)
            get_ai_response(messages)
            get_ai_response(messages)
        use = LessonUse.objects.get(run=run)
        self.assertEqual(use.origin_bug, self.bug)
        self.assertGreaterEqual(use.delivered_at, run.started_at)
        self.assertTrue(run.used_lessons)
        sleep.assert_called_once_with(2)
        page = self.client.get(self.skill_url)
        self.assertContains(page, '<strong class="lesson-count">1</strong>', html=True)
        self.assertContains(page, "Last supplied")
        self.assertEqual(page.context["tracked_lessons"][0]["bug"].last_used, use.delivered_at)
        detail = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
        self.assertContains(detail, "1 tracked lesson supplied")
        self.assertContains(detail, "Prevent blank input")

    @patch("core.ai_service.requests.post")
    def test_retry_demo_uses_real_backoff_and_counts_lesson_once(self, post):
        self.approve()
        self.member.is_staff = True
        self.member.save(update_fields=["is_staff"])
        board = reverse("task_board", args=[self.problem.pk])
        task_url = reverse("run_ai_task", args=[self.problem.pk, self.task.pk])
        self.assertContains(self.client.get(self.skill_url), '<strong class="lesson-count">0</strong>', html=True)
        self.assertNotContains(self.client.get(board), "Run AI with Retry Demo")
        self.assertEqual(self.client.post(task_url, {"retry_demo": "1"}).status_code, 403)
        post.assert_not_called()

        post.return_value = successful_reply()
        with override_settings(BUILDPILOT_RETRY_DEMO=True):
            self.assertContains(self.client.get(board), "Run AI with Retry Demo")
            response = self.client.post(task_url, {"retry_demo": "1"})
            self.assertRedirects(response, reverse("run_history", args=[self.problem.pk]))
            demo = AIRun.objects.get(task=self.task)
            self.assertEqual(demo.run_type, "retry_demo")
            self.assertEqual(demo.status, "succeeded")
            self.assertFalse(demo.steps.filter(actor="native").exists())
            self.task.refresh_from_db()
            self.assertEqual(self.task.status, "ready_ai")
            self.assertEqual(self.task.ai_branch, "ai/task-lesson")
            self.assertEqual(self.task.pull_request_url, "https://github.com/demo/output/pull/10")
            self.assertContains(self.client.get(self.skill_url), '<strong class="lesson-count">1</strong>', html=True)
            self.client.post(task_url)
        normal = AIRun.objects.exclude(pk=demo.pk).get(task=self.task)
        self.assertEqual(normal.steps.get(actor="ai").outputs["attempt"], 1)
        self.assertEqual(post.call_count, 2)
        self.assertEqual(post.call_args_list[0].kwargs["json"]["max_tokens"], 128)
        self.assertNotIn("tools", post.call_args_list[0].kwargs["json"])
        self.assertIn(self.bug.lesson, post.call_args_list[0].kwargs["json"]["messages"][1]["content"])
        failure, retry = demo.steps.filter(actor="ai")
        self.assertEqual(failure.outputs["http_status"], 503)
        self.assertTrue(failure.outputs["simulated_failure"])
        self.assertGreaterEqual(failure.outputs["retry_wait_seconds"], 2)
        self.assertEqual(retry.outputs["http_status"], 200)
        self.assertEqual(demo.lesson_uses.get().origin_bug, self.bug)
        self.assertEqual(normal.lesson_uses.get().origin_bug, self.bug)
        detail = self.client.get(reverse("run_detail", args=[self.problem.pk, demo.pk]))
        self.assertContains(detail, "Controlled Retry Demonstration")
        self.assertContains(detail, "Simulated temporary provider failure")
        self.assertContains(detail, "Actual Retry Wait Time")
        self.assertContains(detail, "Automatic Retry Policy: Up to 2 retries per request")
        self.assertContains(detail, "Maximum total attempts: 3 (1 initial attempt + 2 retries)")
        self.assertContains(detail, "1 tracked lesson supplied")
        normal_detail = self.client.get(reverse("run_detail", args=[self.problem.pk, normal.pk]))
        self.assertContains(normal_detail, "No automatic retries were recorded for this run.")

    @override_settings(BUILDPILOT_RETRY_DEMO=True)
    @patch("core.ai_service.requests.post")
    def test_retry_demo_requires_csrf_staff_membership_and_ready_task(self, post):
        task_url = reverse("run_ai_task", args=[self.problem.pk, self.task.pk])
        payload = {"retry_demo": "1"}
        self.assertEqual(DjangoClient().post(task_url, payload).status_code, 302)
        self.assertEqual(self.client.post(task_url, payload).status_code, 403)
        self.outsider.is_staff = True
        self.outsider.save(update_fields=["is_staff"])
        self.client.force_login(self.outsider)
        self.assertRedirects(self.client.post(task_url, payload), reverse("problems"))
        self.member.is_staff = True
        self.member.save(update_fields=["is_staff"])
        self.client.force_login(self.member)
        csrf_browser = DjangoClient(enforce_csrf_checks=True)
        csrf_browser.force_login(self.member)
        self.assertEqual(csrf_browser.post(task_url, payload).status_code, 403)
        self.assertEqual(self.client.get(task_url).status_code, 405)
        Task.objects.filter(pk=self.task.pk).update(status="done")
        self.assertEqual(self.client.post(task_url, payload).status_code, 403)
        self.assertFalse(AIRun.objects.exists())
        post.assert_not_called()

    @patch("core.ai_service.requests.post")
    def test_failed_request_and_prompt_without_skill_do_not_count(self, post):
        skill = self.approve()
        post.side_effect = [provider_response(401), successful_reply()]
        with self.assertRaises(AIProviderError):
            with observe_run(self.problem, self.task, "build", self.task.ai_branch, MODEL_NAME) as failed:
                stage_project_lessons(skill.content)
                get_ai_response([{"role": "user", "content": skill.content}])
        with observe_run(self.problem, self.task, "build", self.task.ai_branch, MODEL_NAME) as no_skill:
            stage_project_lessons(skill.content)
            get_ai_response([{"role": "user", "content": "Different prompt."}])
        self.assertFalse(failed.used_lessons)
        self.assertFalse(no_skill.used_lessons)
        self.assertFalse(LessonUse.objects.exists())

    @patch("core.ai_service.requests.post")
    def test_two_approved_lesson_markers_track_independently(self, post):
        skill = self.approve()
        historical_bug = BugReport.objects.create(
            workspace=self.workspace, task=self.task, title="Earlier fix",
            status="resolved", lesson="Check the boundary condition.",
        )
        self.assertTrue(save_bug_lesson(historical_bug))
        skill.refresh_from_db()
        post.return_value = successful_reply()
        with observe_run(self.problem, self.task, "build", self.task.ai_branch, MODEL_NAME) as run:
            stage_project_lessons(skill.content)
            get_ai_response([{"role": "user", "content": skill.content}])
        self.assertEqual(
            set(run.lesson_uses.values_list("origin_bug_id", flat=True)),
            {self.bug.pk, historical_bug.pk},
        )
        page = self.client.get(self.skill_url)
        self.assertEqual(
            {entry["bug"].pk: entry["bug"].usage_count for entry in page.context["tracked_lessons"]},
            {self.bug.pk: 1, historical_bug.pk: 1},
        )

    @patch("core.ai_service.requests.post")
    @patch("core.views.get_bug_base_branch", return_value="main")
    def test_task_build_rework_and_later_bug_fix_deliver_the_lesson(self, base, post):
        self.approve()
        post.return_value = successful_reply()
        task_url = reverse("run_ai_task", args=[self.problem.pk, self.task.pk])
        self.client.post(task_url)
        Task.objects.filter(pk=self.task.pk).update(status="sent_back", review_comment="Review feedback")
        self.client.post(task_url)
        next_bug = BugReport.objects.create(
            workspace=self.workspace, task=self.task, title="Another bug", status="ready_ai",
        )
        self.client.post(reverse("run_ai_bug", args=[self.problem.pk, next_bug.pk]))
        self.assertEqual(
            set(LessonUse.objects.filter(origin_bug=self.bug).values_list("run__run_type", flat=True)),
            {"build", "rework", "bug"},
        )
        self.assertEqual(LessonUse.objects.filter(origin_bug=self.bug).count(), 3)
        # Successful provider delivery still counts when the model omits required GitHub tools.
        self.assertFalse(LessonUse.objects.exclude(run__status="failed").exists())

    @patch("core.ai_service.requests.post")
    def test_edits_are_supplied_and_removed_blocks_stop_counting(self, post):
        skill = self.approve()
        post.return_value = successful_reply()
        self.edit(skill, skill.content.replace("Validate blank input.", "Check whitespace-only input."))
        with observe_run(self.problem, self.task, "build", self.task.ai_branch, MODEL_NAME):
            stage_project_lessons(skill.content)
            get_ai_response([{"role": "user", "content": skill.content}])
        self.assertContains(self.client.get(self.skill_url), "Check whitespace-only input.")
        self.assertIn("Check whitespace-only input.", post.call_args.kwargs["json"]["messages"][0]["content"])
        self.edit(skill, skill.content.replace("Check whitespace-only input.", ""))
        self.assertNotContains(self.client.get(self.skill_url), "Later AI runs supplied")
        with observe_run(self.problem, self.task, "build", self.task.ai_branch, MODEL_NAME):
            stage_project_lessons(skill.content)
            get_ai_response([{"role": "user", "content": skill.content}])
        self.assertEqual(LessonUse.objects.count(), 1)

    @patch("core.ai_service.requests.post")
    def test_original_bug_foreign_project_and_historical_run_are_excluded(self, post):
        skill = self.approve()
        post.return_value = successful_reply()
        for problem, item, kind in (
            (self.problem, self.bug, "bug"),
            (self.other_problem, self.other_task, "build"),
        ):
            with observe_run(problem, item, kind, "ai/fixture", MODEL_NAME):
                stage_project_lessons(skill.content)
                get_ai_response([{"role": "user", "content": skill.content}])
        historical = AIRun.objects.create(
            workspace=self.workspace, problem=self.problem, task=self.task,
            run_type="build", used_lessons=True,
        )
        detail_url = reverse("run_detail", args=[self.problem.pk, historical.pk])
        self.assertContains(self.client.get(detail_url), "before individual delivery was tracked")
        self.assertFalse(LessonUse.objects.exists())
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.skill_url).status_code, 404)
        self.assertEqual(self.client.get(detail_url).status_code, 404)
