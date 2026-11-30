from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .ai_service import AIProviderError, AIQuotaExceeded, get_ai_response
from .models import (
    AIRun, BrainstormMessage, BrainstormSession, BugReport, Client, Problem,
    RequirementDocument, RequirementVersion, Task, TechnicalPlan, Workspace, WorkspaceMember,
)


def provider_response(status, body=None, headers=None):
    return SimpleNamespace(
        status_code=status, ok=200 <= status < 300, headers=headers or {},
        json=lambda: body if body is not None else {},
    )


QUOTA_TEXT = "The OpenRouter free AI quota is exhausted"
RESET = datetime(2026, 11, 28, tzinfo=timezone.utc)


@patch("core.ai_service.OPENROUTER_API_KEY", "mock-api-key")
@patch("core.ai_service.requests.post")
class ProviderResponseTests(SimpleTestCase):
    def test_quota_reset_uses_response_or_provider_headers(self, post):
        epoch_ms = str(int(RESET.timestamp() * 1000))
        for response in (
            provider_response(429, headers={"X-RateLimit-Reset": epoch_ms}),
            provider_response(429, body={
                "error": {"metadata": {"headers": {"X-RateLimit-Reset": epoch_ms}, "raw": "private data"}},
            }),
            provider_response(429, headers={"Retry-After": "Sat, 28 Nov 2026 00:00:00 GMT"}),
        ):
            with self.subTest(response=response):
                post.reset_mock()
                post.return_value = response
                with self.assertRaises(AIQuotaExceeded) as raised:
                    get_ai_response([])
                self.assertIn(QUOTA_TEXT, str(raised.exception))
                self.assertIn("28 Nov 2026, 00:00 UTC", str(raised.exception))
                self.assertNotIn("private data", str(raised.exception))
                post.assert_called_once()
                payload = post.call_args.kwargs["json"]
                self.assertEqual(payload["model"], "nvidia/nemotron-3.5-super-vl:free")
                self.assertEqual(payload["provider"]["max_price"], {"prompt": 0, "completion": 0})

    def test_non_json_rate_limit_uses_response_headers(self, post):
        response = requests.Response()
        response.status_code = 429
        response.headers["Retry-After"] = "Tue, 01 Dec 2026 00:00:00 GMT"
        response._content = b"<html>Too Many Requests</html>"
        post.return_value = response

        with self.assertRaisesRegex(AIQuotaExceeded, "01 Dec 2026, 00:00 UTC"):
            get_ai_response([])

        post.assert_called_once()

    def test_provider_login_network_timeout_and_malformed_responses(self, post):
        for result, expected in (
            (provider_response(401, {"error": "private credential"}), "check the API key"),
            (provider_response(403, {"error": "private access policy"}), "check the API key"),
            (provider_response(503, {"error": "private provider response"}), "could not complete"),
            (provider_response(200, {"choices": []}), "unusable response"),
            (provider_response(200, {"choices": [{"message": {"content": ""}}]}), "empty response"),
            (requests.ConnectionError("private network details"), "could not reach"),
            (requests.Timeout("private request details"), "too long"),
        ):
            with self.subTest(expected=expected):
                post.reset_mock()
                post.side_effect = result if isinstance(result, Exception) else None
                post.return_value = result
                with self.assertRaisesRegex(AIProviderError, expected) as raised:
                    get_ai_response([])
                self.assertNotIn("private", str(raised.exception))
                self.assertNotIn("mock-api-key", str(raised.exception))
                post.assert_called_once()

    def test_missing_key_is_reported_without_sending_a_request(self, post):
        with patch("core.ai_service.OPENROUTER_API_KEY", None):
            with self.assertRaisesRegex(AIProviderError, "API key is missing"):
                get_ai_response([])
        post.assert_not_called()


    def test_quota_error_in_optional_bug_summary_keeps_confirmed_fix(self, post):
        from .ai_service import run_ai_bug_fix
        from .tests import successful_build

        bug = SimpleNamespace(
            id=1, title="Fixture bug", task=SimpleNamespace(title="Fixture task", description=""),
            steps_to_reproduce="", expected_behavior="", actual_behavior="", review_comment="",
        )
        branch = "ai/bug-1-test"
        post.return_value = provider_response(429)
        with patch("core.ai_service.run_ai_build", return_value=successful_build(branch, "main")):
            result = run_ai_bug_fix(bug, branch)
        self.assertTrue(result["success"])
        self.assertEqual(result["changed_files"], ["app.py"])
        self.assertIn(QUOTA_TEXT, result["summary_warning"])
        post.assert_called_once()


@patch("core.ai_service.OPENROUTER_API_KEY", "mock-api-key")
@patch("core.ai_service.requests.post")
class WorkflowProviderErrorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="provider_error_fixture")
        cls.workspace = Workspace.objects.create(name="Provider error workspace")
        WorkspaceMember.objects.create(workspace=cls.workspace, user=cls.user)
        client = Client.objects.create(workspace=cls.workspace, name="Fixture client")
        cls.problem = Problem.objects.create(
            workspace=cls.workspace, client=client, description="Keep existing project progress.",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def url(self, name, *args):
        return reverse(name, args=[self.problem.pk, *args])

    def assert_quota_notice(self, response):
        self.assertContains(response, QUOTA_TEXT)
        self.assertNotContains(response, "private provider response")

    def test_initial_quota_failure_can_be_retried_but_refresh_does_not_call_ai(self, post):
        post.return_value = provider_response(429)
        path = self.url("brainstorm")
        failed = self.client.get(path)
        self.assert_quota_notice(failed)
        self.assertContains(failed, "Retry AI Reply")
        self.assertContains(failed, 'href="/"')
        self.assertContains(failed, 'href="/problems/"')
        self.client.get(path)
        post.assert_called_once()
        self.assertFalse(BrainstormMessage.objects.filter(session__problem=self.problem).exists())

        post.return_value = provider_response(200, {"choices": [{"message": {"content": "What matters first?"}}]})
        self.assertContains(self.client.post(path, {"action": "retry", "latest_message": ""}, follow=True),
                            "What matters first?")
        self.client.post(path, {"action": "retry", "latest_message": ""})
        self.assertEqual(post.call_count, 2)
        self.assertEqual(BrainstormMessage.objects.filter(session__problem=self.problem).count(), 1)

    def test_brainstorm_failure_preserves_input_and_retry_does_not_duplicate_it(self, post):
        session = BrainstormSession.objects.create(workspace=self.workspace, problem=self.problem)
        question = session.messages.create(workspace=self.workspace, sender="ai", message="What do you need?")
        post.return_value = provider_response(429, {"error": {"message": "private provider response"}})
        path = self.url("brainstorm")
        submission = {"message": "Keep this project note.", "latest_message": question.pk}
        failed = self.client.post(path, submission, follow=True)
        self.assert_quota_notice(failed)
        self.assertContains(failed, submission["message"])
        self.client.get(path)
        self.client.post(path, submission)
        post.assert_called_once()

        pending = session.messages.get(sender="consultant")
        post.return_value = provider_response(200, {"choices": [{"message": {"content": "Note understood."}}]})
        retry = {"action": "retry", "latest_message": pending.pk}
        self.assertContains(self.client.post(path, retry, follow=True), "Note understood.")
        self.client.post(path, retry)
        self.assertEqual(post.call_count, 2)
        self.assertEqual(list(session.messages.order_by("pk").values_list("message", flat=True)), [
            "What do you need?", submission["message"], "Note understood.",
        ])

    def test_stale_brainstorm_submission_keeps_unsubmitted_text(self, post):
        session = BrainstormSession.objects.create(workspace=self.workspace, problem=self.problem)
        session.messages.create(workspace=self.workspace, sender="ai", message="A newer reply.")
        response = self.client.post(self.url("brainstorm"), {
            "latest_message": "", "message": "Unsent draft.",
        })
        self.assertContains(response, "Unsent draft.")
        self.assertContains(response, "The conversation changed.")
        post.assert_not_called()

    def test_requirements_plan_and_task_generation_preserve_progress_on_quota_error(self, post):
        post.return_value = provider_response(429)
        requirements = self.url("requirements")
        plan_page = self.url("technical_plan")
        self.assertContains(
            self.client.post(requirements, {"action": "generate"}, follow=True),
            "Add a brainstorming message before generating requirements.",
        )
        post.assert_not_called()
        session = BrainstormSession.objects.create(workspace=self.workspace, problem=self.problem)
        session.messages.create(workspace=self.workspace, sender="consultant", message="A saved idea.")
        self.assert_quota_notice(self.client.post(requirements, {"action": "generate"}, follow=True))
        self.assertFalse(RequirementDocument.objects.filter(problem=self.problem).exists())

        document = RequirementDocument.objects.create(
            workspace=self.workspace, problem=self.problem, status="approved",
        )
        version = RequirementVersion.objects.create(
            workspace=self.workspace, document=document, version_number=1,
            problem_statement="Preserve the approved requirements.",
        )
        self.assert_quota_notice(self.client.post(plan_page, {"action": "generate"}, follow=True))
        self.assertFalse(TechnicalPlan.objects.filter(problem=self.problem).exists())

        plan = TechnicalPlan.objects.create(
            workspace=self.workspace, problem=self.problem, status="draft", content="Keep this draft plan.",
        )
        failed = self.client.post(plan_page, {"action": "approve"}, follow=True)
        self.assert_quota_notice(failed)
        self.assertContains(failed, plan.content)
        plan.refresh_from_db()
        version.refresh_from_db()
        self.assertEqual(plan.status, "draft")
        self.assertEqual(version.problem_statement, "Preserve the approved requirements.")
        self.assertFalse(Task.objects.filter(technical_plan=plan).exists())
        self.client.get(plan_page)
        self.assertEqual(post.call_count, 3)

    def test_task_build_and_bug_fix_restore_status_and_render_quota_details(self, post):
        post.return_value = provider_response(429, headers={"Retry-After": "Sat, 28 Nov 2026 00:00:00 GMT"})
        plan = TechnicalPlan.objects.create(workspace=self.workspace, problem=self.problem, status="approved")
        task = Task.objects.create(
            workspace=self.workspace, technical_plan=plan, title="Build fixture",
            status="ready_ai", ai_branch="ai/build-fixture", pull_request_url="https://github.com/mock/repo/pull/1",
        )
        build = self.client.post(self.url("run_ai_task", task.pk), follow=True)
        self.assert_quota_notice(build)
        self.assertContains(build, "28 Nov 2026, 00:00 UTC")
        task.refresh_from_db()
        self.assertEqual(task.status, "ready_ai")
        self.assertEqual(AIRun.objects.get(task=task).status, "failed")

        bug = BugReport.objects.create(
            workspace=self.workspace, task=task, title="A saved bug", status="ready_ai",
        )
        with patch("core.views.get_bug_base_branch", return_value="main"):
            fix = self.client.post(self.url("run_ai_bug", bug.pk), follow=True)
        self.assert_quota_notice(fix)
        self.assertContains(fix, "28 Nov 2026, 00:00 UTC")
        bug.refresh_from_db()
        self.assertEqual(bug.status, "ready_ai")
        self.assertEqual(AIRun.objects.get(bug=bug).status, "failed")
        self.assertEqual(post.call_count, 2)
