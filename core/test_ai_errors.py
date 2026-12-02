from types import SimpleNamespace
from unittest.mock import patch

import json

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .ai_service import AIProviderError, AIQuotaExceeded, get_ai_response, run_ai_bug_fix, run_ai_build
from .models import (
    AIRun, BrainstormMessage, BrainstormSession, BugReport, Client, Problem,
    RequirementDocument, RequirementVersion, Task, TechnicalPlan, Workspace, WorkspaceMember,
)


def provider_response(status, body=None, headers=None):
    return SimpleNamespace(
        status_code=status, ok=200 <= status < 300, headers=headers or {},
        json=lambda: body if body is not None else {},
    )


def daily_quota_response(*, headers=None):
    return provider_response(429, {"error": {"message": "Daily quota exhausted"}}, headers=headers)


QUOTA_TEXT = "The Gemini API quota is exhausted"


@patch("core.ai_service.GEMINI_API_KEY", "mock-api-key")
@patch("core.ai_service.requests.post")
class ProviderResponseTests(SimpleTestCase):
    def test_text_response_uses_gemini_endpoint_model_and_auth(self, post):
        post.return_value = provider_response(200, {"choices": [{"message": {"content": "Plan ready."}}]})

        self.assertEqual(get_ai_response([]), "Plan ready.")

        post.assert_called_once()
        self.assertEqual(
            post.call_args.args[0], "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        )
        self.assertEqual(post.call_args.kwargs["headers"], {
            "Authorization": "Bearer mock-api-key", "Content-Type": "application/json",
        })
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "gemini-3.5-flash-lite")
        self.assertNotIn("response_format", payload)
        self.assertNotIn("provider", payload)
        self.assertNotIn("max_price", payload)

    def test_native_tool_turns_preserve_signatures_results_and_usage(self, post):
        signature = {"google": {"thought_signature": "opaque-test-signature"}}
        first = {"role": "assistant", "extra_content": signature, "tool_calls": [
            {"id": "list", "type": "function", "extra_content": signature,
             "function": {"name": "list_files", "arguments": "{}"}},
            {"id": "read", "type": "function",
             "function": {"name": "read_file", "arguments": '{"file_path":"README.md"}'}},
        ]}
        second = {"role": "assistant", "content": None, "tool_calls": [
            {"id": "invalid", "type": "function",
             "function": {"name": "read_file", "arguments": "{invalid JSON"}},
        ]}
        usage = {"prompt_tokens": 75, "completion_tokens": 26, "total_tokens": 101}
        post.side_effect = [
            provider_response(200, {
                "choices": [{"message": message, "finish_reason": reason}], "usage": usage,
            })
            for message, reason in (
                (first, "tool_calls"), (second, "tool_calls"),
                ({"role": "assistant", "content": "Finished."}, "stop"),
            )
        ]

        with (
            patch("core.ai_service.execute_tool", side_effect=[["README.md"], "Example README"]) as execute,
            patch("core.ai_service.record_step") as steps,
        ):
            result = run_ai_build([], required_branch="ai/task-fixture")

        self.assertEqual(result["final_answer"], "Finished.")
        self.assertEqual(result["total_tool_calls"], 3)
        self.assertFalse(result["tool_results"][-1]["success"])
        self.assertEqual([call.kwargs["tool_name"] for call in execute.call_args_list], ["list_files", "read_file"])
        self.assertEqual(post.call_count, 3)
        self.assertEqual(post.call_args_list[0].kwargs["json"]["tool_choice"], "auto")
        next_messages = post.call_args_list[1].kwargs["json"]["messages"]
        self.assertEqual(next_messages, [
            first,
            {"role": "tool", "tool_call_id": "list", "content": '["README.md"]'},
            {"role": "tool", "tool_call_id": "read", "content": "Example README"},
        ])
        last_messages = post.call_args.kwargs["json"]["messages"]
        self.assertEqual(last_messages[:-1], [*next_messages, second])
        self.assertEqual(last_messages[-1]["tool_call_id"], "invalid")
        self.assertIn("valid JSON object", json.loads(last_messages[-1]["content"])["error"])
        ai_steps = [call for call in steps.call_args_list if call.args[0] == "ai"]
        self.assertEqual([call.kwargs["outputs"]["usage"] for call in ai_steps], [usage] * 3)
        self.assertEqual(
            [call.kwargs["outputs"]["finish_reason"] for call in ai_steps], ["tool_calls", "tool_calls", "stop"],
        )
        self.assertNotIn("opaque-test-signature", str(steps.call_args_list))

    def test_malformed_tool_envelope_is_rejected_before_dispatch(self, post):
        post.return_value = provider_response(200, {"choices": [{"message": {"tool_calls": [
            {"function": {"name": "list_files", "arguments": "{}"}},
        ]}}]})
        with patch("core.ai_service.execute_tool") as execute:
            with self.assertRaisesRegex(AIProviderError, "unusable response"):
                run_ai_build([], required_branch="ai/task-fixture")
        execute.assert_not_called()

    def test_non_json_rate_limit_uses_response_headers(self, post):
        response = requests.Response()
        response.status_code = 429
        response.headers["Retry-After"] = "Tue, 01 Dec 2099 00:00:00 GMT"
        response._content = b"<html>Too Many Requests</html>"
        post.return_value = response

        with self.assertRaisesRegex(AIQuotaExceeded, "01 Dec 2099, 00:00 UTC"):
            get_ai_response([])

        post.assert_called_once()

    def test_provider_login_network_timeout_and_malformed_responses(self, post):
        for result, expected in (
            (provider_response(401, {"error": "private credential"}), "check the API key"),
            (provider_response(403, {"error": "private access policy"}), "check the API key"),
            (provider_response(400), "HTTP 400"),
            (provider_response(404), "HTTP 404"),
            *((provider_response(status, {"error": "private provider response"}), f"HTTP {status}")
              for status in (500, 502, 503, 504)),
            (provider_response(200, ["invalid response"]), "unusable response"),
            (provider_response(200, {"choices": []}), "unusable response"),
            (provider_response(200, {"choices": [{"message": {"content": ""}}]}), "empty response"),
            (requests.ConnectionError("private network details"), "could not reach"),
            (requests.Timeout("private request details"), "too long"),
        ):
            with self.subTest(expected=expected):
                post.reset_mock()
                post.side_effect = result if isinstance(result, Exception) else None
                post.return_value = result
                with (
                    patch("core.ai_service.sleep"),
                    self.assertRaisesRegex(AIProviderError, expected) as raised,
                ):
                    get_ai_response([])
                self.assertNotIn("private", str(raised.exception))
                self.assertNotIn("mock-api-key", str(raised.exception))
                expected_attempts = 3 if (
                    isinstance(result, (requests.ConnectionError, requests.Timeout))
                    or getattr(result, "status_code", None) in (500, 502, 503, 504)
                ) else 1
                self.assertEqual(post.call_count, expected_attempts)

    def test_invalid_json_is_reported_without_leaking_response_body(self, post):
        response = requests.Response()
        response.status_code = 200
        response._content = b"<html>private body</html>"
        post.return_value = response

        with self.assertRaisesRegex(AIProviderError, "unusable response") as raised:
            get_ai_response([])
        self.assertNotIn("private body", str(raised.exception))

    def test_missing_key_is_reported_without_sending_a_request(self, post):
        with patch("core.ai_service.GEMINI_API_KEY", None):
            with self.assertRaisesRegex(AIProviderError, "API key is missing"):
                get_ai_response([])
        post.assert_not_called()

    def test_bug_fix_rejects_a_final_answer_without_confirmed_github_operations(self, post):
        bug = SimpleNamespace(
            id=1, title="Fixture bug", task=SimpleNamespace(title="Fixture task", description=""),
            steps_to_reproduce="", expected_behavior="", actual_behavior="", review_comment="",
        )
        post.return_value = provider_response(200, {"choices": [{"message": {
            "role": "assistant", "content": "I found the likely cause.",
        }}]})

        with patch("core.ai_service.execute_tool") as execute:
            with self.assertRaisesRegex(RuntimeError, "Missing successful operations: .*open_pull_request"):
                run_ai_bug_fix(bug, "ai/bug-1-test")
        execute.assert_not_called()
        post.assert_called_once()

    def test_quota_error_in_optional_bug_summary_keeps_confirmed_fix(self, post):
        from .tests import successful_build

        bug = SimpleNamespace(
            id=1, title="Fixture bug", task=SimpleNamespace(title="Fixture task", description=""),
            steps_to_reproduce="", expected_behavior="", actual_behavior="", review_comment="",
        )
        branch = "ai/bug-1-test"
        post.return_value = daily_quota_response()
        with patch("core.ai_service.run_ai_build", return_value=successful_build(branch, "main")):
            result = run_ai_bug_fix(bug, branch)
        self.assertTrue(result["success"])
        self.assertEqual(result["changed_files"], ["app.py"])
        self.assertIn(QUOTA_TEXT, result["summary_warning"])
        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["json"]["response_format"], {"type": "json_object"})


@patch("core.ai_service.GEMINI_API_KEY", "mock-api-key")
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
        post.return_value = daily_quota_response()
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
        post.return_value = daily_quota_response()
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
        post.return_value = daily_quota_response()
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
        run = AIRun.objects.get(problem=self.problem, run_type="requirements", steps__actor="ai")
        self.assertEqual(run.status, "failed")
        self.assertEqual(run.steps.get(actor="ai").outputs["http_status"], 429)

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
        post.return_value = daily_quota_response(headers={"Retry-After": "Sat, 28 Nov 2026 00:00:00 GMT"})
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
        run = AIRun.objects.get(bug=bug)
        self.assertEqual(run.status, "failed")
        self.assertEqual(run.model, "gemini-3.5-flash-lite")
        self.assertEqual(run.steps.get(actor="ai").outputs["http_status"], 429)
        self.assertEqual(post.call_count, 2)
