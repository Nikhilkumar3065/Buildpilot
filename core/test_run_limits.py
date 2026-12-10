from datetime import timedelta
from decimal import Decimal
from unittest.mock import call, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .ai_service import AIProviderError, MODEL_NAME, get_ai_response, run_ai_bug_fix, run_ai_build
from .execution import notify_reviewer
from .models import AIRun, AIRunStep, BugReport, Client, Problem, Task, TechnicalPlan, Workspace, WorkspaceAISettings, WorkspaceMember
from .run_log import RunLimitReached, observe_run, utc_day
from .test_ai_errors import daily_quota_response, provider_response


def completion(message, *, input_tokens=12, output_tokens=5, total_tokens=20):
    return provider_response(200, {
        "choices": [{"message": {"role": "assistant", **message}}],
        "usage": {
            "prompt_tokens": input_tokens, "completion_tokens": output_tokens, "total_tokens": total_tokens,
        },
    })


def tool_call(name, arguments):
    return {"id": name, "type": "function", "function": {"name": name, "arguments": arguments}}


@override_settings(GEMINI_INPUT_USD_PER_MILLION="2", GEMINI_OUTPUT_USD_PER_MILLION="4")
@patch("core.ai_service.GEMINI_API_KEY", "test-key")
class RunLimitsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.workspace = Workspace.objects.create(name="Demo workspace")
        cls.other_workspace = Workspace.objects.create(name="Other workspace")
        cls.user = get_user_model().objects.create_user(username="run-limits-member")
        WorkspaceMember.objects.create(user=cls.user, workspace=cls.workspace)
        client = Client.objects.create(name="Demo client", workspace=cls.workspace)
        cls.problem = Problem.objects.create(workspace=cls.workspace, client=client, description="Demo problem")
        cls.plan = TechnicalPlan.objects.create(workspace=cls.workspace, problem=cls.problem, status="approved")

    def setUp(self):
        self.client.force_login(self.user)

    @patch("core.ai_service.requests.post")
    def test_daily_limit_records_cost_blocks_provider_and_resets_at_midnight(self, post):
        path = reverse("ai_settings")
        payload = {"action": "daily_cost", "project": self.problem.pk, "daily_cost_limit": "0.000056"}
        self.assertRedirects(self.client.post(path, payload), f"{path}?project={self.problem.pk}")
        outsider_client = Client.objects.create(workspace=self.other_workspace, name="Outside")
        outside = Problem.objects.create(workspace=self.other_workspace, client=outsider_client)
        self.assertEqual(self.client.post(path, {**payload, "project": outside.pk}).status_code, 404)
        same_workspace = Problem.objects.create(workspace=self.workspace, client=self.problem.client)
        AIRun.objects.create(
            workspace=self.workspace, problem=same_workspace, run_type="build", usage={"estimated_cost": "1"},
        )
        post.return_value = completion({"content": "ok"})
        with self.assertRaises(RunLimitReached), observe_run(self.problem, None, "brainstorm", "", MODEL_NAME):
            get_ai_response([{"role": "user", "content": "Explain this project"}])
        with self.assertRaises(RunLimitReached), observe_run(self.problem, None, "requirements", "", MODEL_NAME) as run:
            self.fail("A project already at its daily limit admitted another run.")
        post.assert_called_once()
        run = AIRun.objects.get(run_type="requirements")
        self.assertIn("Daily project cost limit reached", run.limit_reason)
        self.assertContains(self.client.get(f"{path}?project={self.problem.pk}"), "Daily project cost limit reached")
        with patch("core.run_log.utc_day", return_value=utc_day() + timedelta(days=1)):
            with observe_run(self.problem, None, "build", "", MODEL_NAME):
                pass

    @patch("core.ai_service.sleep")
    @patch("core.ai_service.requests.post")
    def test_daily_budget_counts_priced_failed_attempt_and_stops_after_overshoot(self, post, sleep):
        Problem.objects.filter(pk=self.problem.pk).update(daily_cost_limit="0.000060")
        post.side_effect = [
            provider_response(503, body={"usage": {"prompt_tokens": 4, "completion_tokens": 0, "total_tokens": 4}}),
            completion({"content": "Finished"}),
        ]
        with self.assertRaisesRegex(RunLimitReached, "Daily project cost limit reached"), observe_run(
            self.problem, None, "brainstorm", "", MODEL_NAME,
        ) as run:
            get_ai_response([{"role": "user", "content": "Explain this project"}])
        run.refresh_from_db()
        self.assertEqual(run.usage["requests"], 2)
        self.assertEqual(Decimal(run.usage["cost_by_utc_day"][utc_day().isoformat()]), Decimal("0.000064"))
        sleep.assert_called_once_with(2)

    @patch("core.execution.update_pull_request_summary", return_value="a" * 40)
    @patch("core.execution.run_ai_build")
    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    def test_task_rework_persists_updated_summary_in_run_log(self, build, update):
        from .tests import successful_build

        item = Task.objects.create(
            workspace=self.workspace, technical_plan=self.plan, title="Update scope",
            status="sent_back", review_comment="Reject empty input",
            ai_branch="ai/task-scope", pull_request_url="https://github.com/demo/output/pull/10",
        )
        build.return_value = successful_build(item.ai_branch, "main")
        build.return_value["final_answer"] = '{"summary":"Reject empty input.","risk":"medium"}'
        self.client.post(reverse("run_ai_task", args=[self.problem.pk, item.pk]))
        item.refresh_from_db()
        self.assertEqual(item.status, "needs_human_check")
        update.assert_called_once_with(item.pull_request_url, item.ai_branch,
                                       summary="Reject empty input.", risk="medium")
        run = AIRun.objects.get(task=item, run_type="rework")
        page = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
        self.assertContains(page, "Reject empty input.")
        self.assertContains(page, "Risk level medium")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                       EMAIL_HOST="smtp.invalid", DEFAULT_FROM_EMAIL="buildpilot@example.test")
    def test_reviewer_email_is_workspace_scoped_and_once_per_run(self):
        self.user.email = "reviewer@example.test"
        self.user.save(update_fields=["email"])
        reviewer = WorkspaceMember.objects.get(user=self.user)
        config = WorkspaceAISettings.objects.create(workspace=self.workspace, reviewer=reviewer)
        item = Task.objects.create(workspace=self.workspace, technical_plan=self.plan, title="Update validation")

        def proposal(head_sha="a" * 40):
            run = AIRun.objects.create(
                workspace=self.workspace, problem=self.problem, task=item, run_type="build",
                pull_request_url="https://github.com/demo/output/pull/10",
            )
            AIRunStep.objects.create(run=run, name="Pull request", success=True,
                                     outputs={"pr_summary": "Validate empty inputs.", "pr_risk": "medium",
                                              "pr_head_sha": head_sha})
            return run

        run = proposal()
        notify_reviewer(run, self.problem, item)
        notify_reviewer(run, self.problem, item)
        duplicate = proposal()
        notify_reviewer(duplicate, self.problem, item)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [self.user.email])
        self.assertIn("BuildPilot review requested", message.subject)
        for expected in (item.title, "Validate empty inputs.", "medium", run.pull_request_url):
            self.assertIn(expected, message.body)
        with patch("core.execution.send_mail", side_effect=OSError):
            failed = proposal("b" * 40)
            notify_reviewer(failed, self.problem, item)
        self.assertFalse(failed.steps.get(name="Reviewer email").success)
        config.reviewer = WorkspaceMember.objects.create(user=self.user, workspace=self.other_workspace)
        config.save(update_fields=["reviewer"])
        unconfigured = proposal("c" * 40)
        notify_reviewer(unconfigured, self.problem, item)
        self.assertEqual(unconfigured.steps.get(name="Reviewer email").error, "Choose a reviewer in AI Settings.")
        self.assertEqual(len(mail.outbox), 1)

    def test_settings_validation_and_workspace_isolation(self):
        path = reverse("ai_settings")
        other = WorkspaceAISettings.objects.create(workspace=self.other_workspace, max_total_tokens=9)
        invalid = self.client.post(path, {
            "workspace": other.workspace_id, "max_total_tokens": 0,
            "max_tool_calls": 21, "max_estimated_cost": "-1",
        })
        self.assertEqual(set(invalid.context["form"].errors), {
            "max_total_tokens", "max_tool_calls", "max_estimated_cost",
        })
        self.assertFalse(WorkspaceAISettings.objects.filter(workspace=self.workspace).exists())
        payload = {
            "workspace": other.workspace_id, "max_total_tokens": 100,
            "max_tool_calls": 5, "max_estimated_cost": "0.02",
        }
        with override_settings(GEMINI_INPUT_USD_PER_MILLION=None):
            self.assertContains(self.client.post(path, payload), "Configure both Gemini pricing rates")
        self.assertRedirects(self.client.post(path, payload), path)
        current = WorkspaceAISettings.objects.get(workspace=self.workspace)
        self.assertEqual((current.max_total_tokens, current.max_tool_calls), (100, 5))
        self.assertEqual(current.max_estimated_cost, Decimal("0.02"))
        other.refresh_from_db()
        self.assertEqual(other.max_total_tokens, 9)
        self.client.force_login(get_user_model().objects.create_user(username="no-workspace"))
        self.assertEqual(self.client.post(path, payload).status_code, 403)

    @patch("core.ai_service.sleep")
    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool")
    def test_retry_preserves_usage_and_never_replays_a_github_write(self, execute, post, sleep):
        branch = "ai/fixture"
        edit = tool_call("commit_and_push", '{"branch_name":"ai/fixture","file_path":"app.py"}')
        execution_response = completion({"tool_calls": [edit]})
        post.side_effect = [
            execution_response,
            provider_response(429, headers={"Retry-After": "3"}, body={
                "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
            }),
            completion({"content": "Finished"}, input_tokens=20, output_tokens=6, total_tokens=30),
        ]
        execute.return_value = {"content": {"path": "app.py"}}
        with (
            patch("core.ai_service.monotonic", return_value=0) as clock,
            observe_run(self.problem, None, "build", branch, MODEL_NAME) as run,
        ):
            def advance_clock(delay):
                clock.return_value += delay + 0.125

            sleep.side_effect = advance_clock
            self.assertEqual(run_ai_build([], required_branch=branch)["final_answer"], "Finished")

        run.refresh_from_db()
        self.assertEqual(run.usage["requests"], 3)
        self.assertEqual(run.usage["prompt_tokens"], 34)
        self.assertEqual(run.usage["completion_tokens"], 12)
        self.assertEqual(run.usage["total_tokens"], 53)
        self.assertEqual(Decimal(run.usage["estimated_cost"]), Decimal("0.000144"))
        self.assertEqual(run.tool_call_count, 1)
        self.assertEqual(run.changed_files, ["app.py"])
        execute.assert_called_once()
        sleep.assert_called_once_with(3)
        self.assertEqual(post.call_args_list[1].kwargs["json"], post.call_args_list[2].kwargs["json"])
        steps = list(run.steps.filter(actor="ai"))
        self.assertEqual([step.outputs["attempt"] for step in steps], [1, 1, 2])
        self.assertEqual([step.outputs["http_status"] for step in steps], [200, 429, 200])
        self.assertEqual([step.success for step in steps], [True, False, True])
        self.assertEqual([step.outputs["request_sequence"] for step in steps], [1, 2, 2])
        self.assertEqual(steps[1].outputs["retry_delay_seconds"], 3)
        self.assertEqual(steps[1].outputs["retry_wait_seconds"], 3.125)
        self.assertLessEqual(steps[1].outputs["attempt_started_at"], steps[1].outputs["attempt_finished_at"])
        self.assertLessEqual(steps[1].outputs["attempt_finished_at"], steps[2].outputs["attempt_started_at"])
        detail = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
        for label in ("Input tokens 34", "Total tokens 53", "Attempt 2", "Configured Backoff 3 seconds",
                      "Actual Retry Wait Time", "3.125 seconds", "Request 2"):
            self.assertContains(detail, label)
        for key in ("attempt_started_at", "attempt_finished_at", "retry_wait_seconds", "request_sequence"):
            steps[1].outputs.pop(key)
        steps[1].save(update_fields=["outputs"])
        historical = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
        self.assertContains(historical, "Retry wait time was not recorded for this execution.")
        self.assertNotContains(historical, "0.000 seconds")

    @patch("core.ai_service.sleep")
    @patch("core.ai_service.requests.post")
    def test_only_two_retries_and_no_daily_quota_retry(self, post, sleep):
        for response, attempts in (
            (provider_response(503), 3), (daily_quota_response(), 1),
            (provider_response(401), 1), (provider_response(404), 1),
        ):
            with self.subTest(status=response.status_code):
                post.reset_mock()
                sleep.reset_mock()
                post.return_value = response
                with self.assertRaises(AIProviderError), observe_run(self.problem, None, "brainstorm", "", MODEL_NAME) as run:
                    get_ai_response([])
                self.assertEqual(post.call_count, attempts)
                self.assertEqual(sleep.call_args_list, [call(2), call(4)] if attempts == 3 else [])
                self.assertEqual(run.usage["requests"], attempts)
                attempts_logged = run.steps.filter(name="Gemini completion")
                self.assertEqual(list(attempts_logged.values_list("outputs__attempt", flat=True)), list(range(1, attempts + 1)))
                if attempts == 3:
                    detail = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
                    self.assertEqual(detail.context["retry_count"], 2)
                    self.assertContains(detail, "Attempt 3")

    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool")
    def test_token_limit_stops_task_before_github_and_restores_status(self, execute, post):
        WorkspaceAISettings.objects.create(workspace=self.workspace, max_total_tokens=15)
        task = Task.objects.create(
            workspace=self.workspace, technical_plan=self.plan, title="Demo task", status="ready_ai",
        )
        post.return_value = completion({"tool_calls": [tool_call("list_files", "{}")]})
        self.client.post(reverse("run_ai_task", args=[self.problem.pk, task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.status, "ready_ai")
        run = AIRun.objects.get(task=task)
        self.assertEqual(run.status, "failed")
        self.assertEqual(run.limit_reason, "Total token limit reached.")
        self.assertEqual(run.usage["total_tokens"], 20)
        self.assertEqual(post.call_args.kwargs["json"]["max_tokens"], 15)
        execute.assert_not_called()

    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool")
    @patch("core.views.get_bug_base_branch", return_value="main")
    def test_tool_limit_stops_bug_before_dispatch_and_restores_status(self, base, execute, post):
        WorkspaceAISettings.objects.create(workspace=self.workspace, max_tool_calls=1)
        task = Task.objects.create(
            workspace=self.workspace, technical_plan=self.plan, title="Demo task",
            ai_branch="ai/demo", pull_request_url="https://github.com/demo/output/pull/1",
        )
        bug = BugReport.objects.create(workspace=self.workspace, task=task, title="Demo bug", status="ready_ai")
        post.return_value = completion({"tool_calls": [
            tool_call("list_files", "{}"), tool_call("read_file", '{"file_path":"README.md"}'),
        ]})
        self.client.post(reverse("run_ai_bug", args=[self.problem.pk, bug.pk]))
        bug.refresh_from_db()
        self.assertEqual(bug.status, "ready_ai")
        run = AIRun.objects.get(bug=bug)
        self.assertEqual(run.status, "failed")
        self.assertIn("maximum tool-call limit", run.limit_reason)
        execute.assert_not_called()

    @patch("core.ai_service.requests.post")
    def test_cost_limit_stops_after_reported_usage(self, post):
        WorkspaceAISettings.objects.create(workspace=self.workspace, max_estimated_cost=Decimal("0.000050"))
        post.return_value = completion({"content": "Finished"})
        with self.assertRaisesRegex(RunLimitReached, "Estimated cost limit reached"):
            with observe_run(self.problem, None, "brainstorm", "", MODEL_NAME) as run:
                get_ai_response([])
        self.assertEqual(post.call_args.kwargs["json"]["max_tokens"], 12)
        self.assertEqual(Decimal(run.usage["estimated_cost"]), Decimal("0.000056"))

    @patch("core.ai_service.sleep")
    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool")
    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    def test_bug_summary_usage_and_confirmed_artifacts_share_one_run(self, execute, post, sleep):
        branch = "ai/bug-1-fixture"
        pr_url = "https://github.com/demo/output/pull/2"
        task = Task.objects.create(workspace=self.workspace, technical_plan=self.plan, title="Demo task")
        bug = BugReport.objects.create(workspace=self.workspace, task=task, title="Demo bug")
        write_args = '{"branch_name":"ai/bug-1-fixture"}'
        post.side_effect = [
            completion({"tool_calls": [
                tool_call("list_files", "{}"), tool_call("read_file", '{"file_path":"app.py"}'),
            ]}),
            completion({"tool_calls": [
                tool_call("create_branch", write_args), tool_call("commit_and_push", write_args),
                tool_call("open_pull_request", write_args),
            ]}),
            completion({"content": "Confirmed fix proposal"}),
            provider_response(502),
            completion({"content": '{"diagnosis":"Fixture diagnosis","lesson":"Fixture lesson"}'}),
        ]
        execute.side_effect = [
            {"files": ["app.py"]}, "Existing file", {},
            {"content": {"path": "app.py"}},
            {"html_url": pr_url, "head": {"ref": branch}, "base": {"ref": "main"}, "state": "open"},
        ]
        with observe_run(self.problem, bug, "bug", branch, MODEL_NAME) as run:
            result = run_ai_bug_fix(bug, branch)
        self.assertEqual(result["diagnosis"], "Fixture diagnosis")
        self.assertEqual(result["lesson"], "Fixture lesson")
        self.assertEqual(run.usage["requests"], 5)
        self.assertEqual(run.usage["total_tokens"], 80)
        self.assertEqual(run.pull_request_url, pr_url)
        self.assertEqual(run.changed_files, ["app.py"])
        self.assertEqual(run.tool_call_count, 5)
        sleep.assert_called_once_with(2)

    @patch("core.ai_service.sleep")
    @patch("core.ai_service.requests.post")
    def test_retry_attempts_count_toward_the_run_request_budget(self, post, sleep):
        post.side_effect = [
            response for _ in range(4)
            for response in (provider_response(503), provider_response(503), completion({"content": "OK"}))
        ]
        with self.assertRaisesRegex(RunLimitReached, "Maximum Gemini requests"):
            with observe_run(self.problem, None, "brainstorm", "", MODEL_NAME) as run:
                for _ in range(5):
                    get_ai_response([])
        self.assertEqual(post.call_count, 12)
        self.assertEqual(sleep.call_count, 8)
        self.assertEqual(run.usage["requests"], 12)
        self.assertEqual(run.usage["total_tokens"], 80)

    def test_historical_usage_is_not_fabricated(self):
        run = AIRun.objects.create(workspace=self.workspace, problem=self.problem, model="historical-model")
        page = self.client.get(reverse("run_detail", args=[self.problem.pk, run.pk]))
        self.assertContains(page, "historical-model")
        self.assertContains(page, "Input tokens Not recorded")
        self.assertContains(page, "Estimated cost Unavailable")
