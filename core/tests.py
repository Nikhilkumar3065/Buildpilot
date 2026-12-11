from unittest.mock import patch
from django.test import SimpleTestCase, TestCase, TransactionTestCase, Client as DjangoClient, override_settings
from django.contrib.auth.models import User
from django.urls import reverse

from .models import (
    AIRun, BrainstormMessage, BrainstormSession, BugReport, RequirementDocument, RequirementVersion,
    Workspace,
    WorkspaceMember,
    Client as ClientModel,
    Problem,
    TechnicalPlan,
    Task,
)


class WorkspaceSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # Create Team A
        cls.user_a = User.objects.create_user(
            username="team_a_user",
            password="TestPassword123!"
        )

        cls.workspace_a = Workspace.objects.create(
            name="Team A Workspace"
        )

        WorkspaceMember.objects.create(
            user=cls.user_a,
            workspace=cls.workspace_a
        )

        # Create Team B
        cls.user_b = User.objects.create_user(
            username="team_b_user",
            password="TestPassword123!"
        )

        cls.workspace_b = Workspace.objects.create(
            name="Team B Workspace"
        )

        WorkspaceMember.objects.create(
            user=cls.user_b,
            workspace=cls.workspace_b
        )

        # Create Team A client
        cls.client_a = ClientModel.objects.create(
            workspace=cls.workspace_a,
            name="Team A Client",
            email="clienta@example.com"
        )

        # Create Team A problem
        cls.problem_a = Problem.objects.create(
            workspace=cls.workspace_a,
            client=cls.client_a,
            description="Team A problem"
        )

        # Create Team B client
        cls.client_b = ClientModel.objects.create(
            workspace=cls.workspace_b,
            name="Team B Private Client",
            email="clientb@example.com"
        )

        # Create Team B problem
        cls.problem_b = Problem.objects.create(
            workspace=cls.workspace_b,
            client=cls.client_b,
            description="Team B private problem"
        )

        # Create approved technical plan for Team A
        cls.plan_a = TechnicalPlan.objects.create(
            workspace=cls.workspace_a,
            problem=cls.problem_a,
            content="Team A technical plan",
            status="approved"
        )

        # Create approved technical plan for Team B
        cls.plan_b = TechnicalPlan.objects.create(
            workspace=cls.workspace_b,
            problem=cls.problem_b,
            content="Team B technical plan",
            status="approved"
        )

        # Create Team A task
        cls.task_a = Task.objects.create(
            workspace=cls.workspace_a,
            technical_plan=cls.plan_a,
            title="Team A task",
            description="This task belongs to Team A",
            status="backlog",
            task_order=1
        )

        # Create Team B task
        cls.task_b = Task.objects.create(
            workspace=cls.workspace_b,
            technical_plan=cls.plan_b,
            title="Team B private task",
            description="This task belongs to Team B",
            status="backlog",
            task_order=1
        )

    def setUp(self):
        # Log in as Team A
        self.browser = DjangoClient()
        self.browser.force_login(self.user_a)

        # Log in as Team B
        self.browser_b = DjangoClient()
        self.browser_b.force_login(self.user_b)

    # TEST 1: Client isolation

    def test_team_a_cannot_view_team_b_clients(self):

        response = self.browser.get(
            reverse("clients")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Team A Client"
        )

        self.assertNotContains(
            response,
            "Team B Private Client"
        )

    # TEST 2: Problem isolation

    def test_team_a_cannot_view_team_b_problems(self):

        response = self.browser.get(
            reverse("problems")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Team A problem"
        )

        self.assertNotContains(
            response,
            "Team B private problem"
        )

    # TEST 3: Reverse client isolation

    def test_team_b_cannot_view_team_a_clients(self):

        response = self.browser_b.get(
            reverse("clients")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Team B Private Client"
        )

        self.assertNotContains(
            response,
            "Team A Client"
        )

    # TEST 4: Reverse problem isolation

    def test_team_b_cannot_view_team_a_problems(self):

        response = self.browser_b.get(
            reverse("problems")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Team B private problem"
        )

        self.assertNotContains(
            response,
            "Team A problem"
        )

    # TEST 5: Direct URL access protection

    def test_team_a_cannot_open_team_b_problem_pages(self):

        protected_urls = [
            reverse(
                "brainstorm",
                args=[self.problem_b.id]
            ),
            reverse(
                "requirements",
                args=[self.problem_b.id]
            ),
            reverse(
                "technical_plan",
                args=[self.problem_b.id]
            ),
            reverse(
                "task_board",
                args=[self.problem_b.id]
            ),
        ]

        for url in protected_urls:

            with self.subTest(url=url):

                response = self.browser.get(url)

                self.assertRedirects(
                    response,
                    reverse("problems"),
                    fetch_redirect_response=False
                )

    # TEST 6: Task board isolation

    def test_team_a_cannot_view_team_b_tasks(self):

        response = self.browser.get(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Team A task"
        )

        self.assertNotContains(
            response,
            "Team B private task"
        )

    # TEST 7: Unauthorized task modification

    def test_team_a_cannot_change_team_b_task(self):

        response = self.browser.post(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
            {
                "action": "update_status",
                "task_id": self.task_b.id,
                "status": "ready_ai",
            }
        )

        self.assertIn(
            response.status_code,
            [302, 403, 404]
        )

        self.task_b.refresh_from_db()

        self.assertEqual(
            self.task_b.status,
            "backlog"
        )

    # TEST 8: Authorized task modification

    def test_team_a_can_update_own_task(self):

        response = self.browser.post(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
            {
                "action": "update_status",
                "task_id": self.task_a.id,
                "status": "ready_ai",
            }
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.task_a.refresh_from_db()

        self.assertEqual(
            self.task_a.status,
            "ready_ai"
        )

    # TEST 9: Unauthorized client association

    def test_team_a_cannot_create_problem_for_team_b_client(self):

        initial_count = Problem.objects.count()

        self.browser.post(
            reverse("problems"),
            {
                "client": self.client_b.id,
                "description": "Unauthorized problem",
            }
        )

        self.assertEqual(
            Problem.objects.count(),
            initial_count
        )

    # TEST 10: Unauthorized deletion attempts

    def test_delete_urls_are_not_exposed(self):

        urls = [
            f"/clients/{self.client_b.id}/delete/",
            f"/problems/{self.problem_b.id}/delete/",
            f"/tasks/{self.task_b.id}/delete/",
        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.browser.post(url)

                self.assertEqual(
                    response.status_code,
                    404
                )

        # Verify records still exist

        self.assertTrue(
            ClientModel.objects.filter(
                id=self.client_b.id
            ).exists()
        )

        self.assertTrue(
            Problem.objects.filter(
                id=self.problem_b.id
            ).exists()
        )

        self.assertTrue(
            Task.objects.filter(
                id=self.task_b.id
            ).exists()
        )

    # TEST 11: Unauthenticated page access

    def test_unauthenticated_user_cannot_access_protected_pages(self):

        anonymous_browser = DjangoClient()

        protected_urls = [
            reverse("home"),
            reverse("clients"),
            reverse("problems"),
            reverse(
                "brainstorm",
                args=[self.problem_a.id]
            ),
            reverse(
                "requirements",
                args=[self.problem_a.id]
            ),
            reverse(
                "technical_plan",
                args=[self.problem_a.id]
            ),
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
        ]

        for url in protected_urls:

            with self.subTest(url=url):

                response = anonymous_browser.get(url)

                self.assertEqual(
                    response.status_code,
                    302
                )

                self.assertTrue(
                    response.url.startswith("/login/")
                )

    # TEST 12: Unauthorized AI execution

    @patch("core.execution.run_ai_build")
    def test_team_a_cannot_run_ai_on_team_b_task(
        self,
        mock_run_ai_build
    ):

        self.task_b.status = "ready_ai"
        self.task_b.save(update_fields=["status"])

        unauthorized_urls = [
            reverse(
                "run_ai_task",
                args=[
                    self.problem_b.id,
                    self.task_b.id
                ]
            ),
            reverse(
                "run_ai_task",
                args=[
                    self.problem_a.id,
                    self.task_b.id
                ]
            ),
        ]

        for url in unauthorized_urls:

            with self.subTest(url=url):

                response = self.browser.post(url)

                self.assertIn(
                    response.status_code,
                    [302, 403, 404]
                )

        mock_run_ai_build.assert_not_called()

        self.task_b.refresh_from_db()

        self.assertEqual(
            self.task_b.status,
            "ready_ai"
        )

    # TEST 13: Logged-out AI execution

    @patch("core.execution.run_ai_build")
    def test_unauthenticated_user_cannot_run_ai(
        self,
        mock_run_ai_build
    ):

        anonymous_browser = DjangoClient()

        self.task_a.status = "ready_ai"
        self.task_a.save(update_fields=["status"])

        response = anonymous_browser.post(
            reverse(
                "run_ai_task",
                args=[
                    self.problem_a.id,
                    self.task_a.id
                ]
            )
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertTrue(
            response.url.startswith("/login/")
        )

        mock_run_ai_build.assert_not_called()

        self.task_a.refresh_from_db()

        self.assertEqual(
            self.task_a.status,
            "ready_ai"
        )

    # TEST 14: Unauthorized human approval

    def test_team_a_cannot_approve_team_b_task(self):

        self.task_b.status = "needs_human_check"

        self.task_b.save(
            update_fields=["status"]
        )

        response = self.browser.post(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
            {
                "action": "approve",
                "task_id": self.task_b.id,
            }
        )

        self.assertIn(
            response.status_code,
            [302, 403, 404]
        )

        self.task_b.refresh_from_db()

        self.assertEqual(
            self.task_b.status,
            "needs_human_check"
        )

        self.assertIsNone(
            self.task_b.reviewed_at
        )

    # TEST 15: Unauthorized human feedback

    def test_team_a_cannot_send_back_team_b_task(self):

        self.task_b.status = "needs_human_check"

        self.task_b.save(
            update_fields=["status"]
        )

        response = self.browser.post(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
            {
                "action": "send_back",
                "task_id": self.task_b.id,
                "review_comment": "Unauthorized feedback",
            }
        )

        self.assertIn(
            response.status_code,
            [302, 403, 404]
        )

        self.task_b.refresh_from_db()

        self.assertEqual(
            self.task_b.status,
            "needs_human_check"
        )

        self.assertEqual(
            self.task_b.review_comment,
            ""
        )

        self.assertIsNone(
            self.task_b.reviewed_at
        )

    # TEST 16: Prevent direct Done status

    def test_task_cannot_be_marked_done_using_status_update(self):

        response = self.browser.post(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
            {
                "action": "update_status",
                "task_id": self.task_a.id,
                "status": "done",
            }
        )

        self.assertIn(
            response.status_code,
            [302, 400, 403]
        )

        self.task_a.refresh_from_db()

        self.assertEqual(
            self.task_a.status,
            "backlog"
        )

    # TEST 17: Authorized human approval

    def test_human_can_approve_own_task(self):

        self.task_a.status = "needs_human_check"

        self.task_a.save(
            update_fields=["status"]
        )

        response = self.browser.post(
            reverse(
                "task_board",
                args=[self.problem_a.id]
            ),
            {
                "action": "approve",
                "task_id": self.task_a.id,
            }
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.task_a.refresh_from_db()

        self.assertEqual(
            self.task_a.status,
            "done"
        )

        self.assertIsNotNone(
            self.task_a.reviewed_at
        )

    def test_returning_user_can_sign_in_and_out(self):
        browser = DjangoClient()
        response = browser.post(reverse("login"), {
            "username": self.user_a.username, "password": "TestPassword123!",
        })
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(browser.get(reverse("logout")).status_code, 405)
        self.assertRedirects(browser.post(reverse("logout")), reverse("login"))

    @override_settings(SIGNUP_ENABLED=False)
    def test_signup_disabled_blocks_registration_but_existing_user_can_sign_in(self):
        browser = DjangoClient()
        signup = reverse("signup")
        self.assertEqual(browser.get(signup).status_code, 403)
        self.assertEqual(browser.post(signup, {
            "username": "blocked_demo_signup",
            "password1": "ScopeGuard-Strong-42",
            "password2": "ScopeGuard-Strong-42",
            "workspace_name": "Blocked demo workspace",
        }).status_code, 403)
        self.assertFalse(User.objects.filter(username="blocked_demo_signup").exists())
        self.assertFalse(Workspace.objects.filter(name="Blocked demo workspace").exists())
        response = browser.post(reverse("login"), {
            "username": self.user_a.username, "password": "TestPassword123!",
        })
        self.assertRedirects(response, reverse("home"))
        self.assertContains(browser.get(reverse("clients")), self.client_a.name)

    @override_settings(SIGNUP_ENABLED=True)
    def test_signup_enabled_creates_workspace_and_signs_in(self):
        browser = DjangoClient()
        response = browser.post(reverse("signup"), {
            "username": "local_demo_signup",
            "password1": "ScopeGuard-Strong-42",
            "password2": "ScopeGuard-Strong-42",
            "workspace_name": "Local demo workspace",
        })
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(WorkspaceMember.objects.filter(
            user__username="local_demo_signup", workspace__name="Local demo workspace",
        ).exists())
        self.assertContains(browser.get(reverse("home")), "Local demo workspace")

    def test_cannot_directly_set_execution_and_review_statuses(self):
        for status in ("ai_building", "needs_human_check", "sent_back"):
            with self.subTest(status=status):
                self.browser.post(reverse("task_board", args=[self.problem_a.pk]), {
                    "action": "update_status", "task_id": self.task_a.pk, "status": status,
                })
                self.task_a.refresh_from_db()
                self.assertEqual(self.task_a.status, "backlog")

    def test_next_task_selects_ready_tasks_in_order_and_excludes_busy_projects(self):
        from .execution import claim_execution, ready_tasks

        self.task_a.status = "ready_ai"
        self.task_a.save(update_fields=["status"])
        next_task = Task.objects.create(
            workspace=self.workspace_a, technical_plan=self.plan_a,
            title="Second", status="ready_ai", task_order=2,
        )
        self.assertEqual(ready_tasks().first(), self.task_a)
        self.assertTrue(claim_execution(self.problem_a, self.task_a, "ready_ai"))
        self.assertFalse(claim_execution(self.problem_a, next_task, "ready_ai"))
        self.assertFalse(ready_tasks().exists())

    def test_timer_requires_enable_and_skips_empty_queue(self):
        from django.core.management import call_command, CommandError

        with self.assertRaises(CommandError):
            call_command("run_ai_timer", once=True)
        with patch("core.management.commands.run_ai_timer.execute_task") as execute:
            call_command("run_ai_timer", enable=True, once=True)
        execute.assert_not_called()

    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    @patch("core.execution.run_ai_build")
    def test_timer_records_success_and_stops_on_quota(self, build):
        from django.core.management import CommandError, call_command
        import requests
        from .ai_service import MODEL_NAME, run_ai_build
        from .models import AIRun

        for task in (self.task_a, self.task_b):
            task.status = "ready_ai"
            task.save(update_fields=["status"])
        first, second = sorted((self.task_a, self.task_b), key=lambda task: (task.task_order, task.pk))
        build.side_effect = lambda **args: successful_build(args["required_branch"], args["base_branch"])
        call_command("run_ai_timer", enable=True, once=True)
        first.refresh_from_db()
        self.assertEqual(first.status, "needs_human_check")
        self.assertEqual(AIRun.objects.get(task=first).model, MODEL_NAME)

        response = requests.Response()
        response.status_code = 429
        response._content = b'{"error":{"message":"Daily quota exhausted"}}'
        build.side_effect = run_ai_build
        with (
            patch("core.ai_service.GEMINI_API_KEY", "test-key"),
            patch("core.ai_service.requests.post", return_value=response) as post,
            self.assertRaisesRegex(CommandError, "Gemini API quota"),
        ):
            call_command("run_ai_timer", enable=True, once=True)
        post.assert_called_once()
        second.refresh_from_db()
        self.assertEqual(second.status, "ready_ai")
        self.assertEqual(AIRun.objects.get(task=second).status, "failed")
        self.assertEqual(build.call_count, 2)

    @patch("core.execution.run_ai_build")
    def test_quota_failure_restores_task_and_records_run(self, build):
        from .ai_service import AIQuotaExceeded
        from .models import AIRun

        build.side_effect = AIQuotaExceeded("Gemini quota reached.")
        self.task_a.status = "ready_ai"
        self.task_a.save(update_fields=["status"])
        self.browser.post(reverse("run_ai_task", args=[self.problem_a.pk, self.task_a.pk]))
        self.task_a.refresh_from_db()
        self.assertEqual(self.task_a.status, "ready_ai")
        self.assertEqual(AIRun.objects.get(task=self.task_a).status, "failed")

    def test_run_log_access_is_scoped_to_workspace_and_project(self):
        from .ai_service import MODEL_NAME
        from .models import AIRun

        run = AIRun.objects.create(
            workspace=self.workspace_b, problem=self.problem_b,
            task=self.task_b, model=MODEL_NAME, run_type="build",
        )
        history = reverse("run_history", args=[self.problem_b.pk])
        detail = reverse("run_detail", args=[self.problem_b.pk, run.pk])
        self.assertEqual(self.browser.get(history).status_code, 404)
        self.assertEqual(self.browser.get(detail).status_code, 404)
        self.assertEqual(self.browser_b.get(detail).status_code, 200)
        self.assertContains(self.browser_b.get(history), f"Run {run.pk}")
        self.assertEqual(self.browser.get(reverse("run_detail", args=[self.problem_a.pk, run.pk])).status_code, 404)

    def test_cross_workspace_writes_and_deletes_are_blocked(self):
        from .models import BugReport, RequirementDocument
        from .skill_service import get_project_skill

        document = RequirementDocument.objects.create(workspace=self.workspace_b, problem=self.problem_b)
        self.plan_b.status = "draft"
        self.plan_b.save(update_fields=["status"])
        bug = BugReport.objects.create(workspace=self.workspace_b, task=self.task_b, title="Private bug")
        skill = get_project_skill(self.workspace_b, self.problem_b)
        original_content = skill.content
        project = [self.problem_b.pk]
        bug_args = [self.problem_b.pk, bug.pk]
        for route in ("requirements", "technical_plan"):
            url = reverse(route, args=project)
            with self.subTest(route=route):
                self.assertRedirects(self.browser.post(url, {"action": "approve"}), reverse("problems"))
                self.assertRedirects(self.browser.delete(url), reverse("problems"))
        for route, args in (
            ("bug_reports", project),
            ("bug_detail", bug_args),
            ("project_skill", project),
            ("download_project_skill", project),
            ("run_history", project),
        ):
            url = reverse(route, args=args)
            with self.subTest(route=route):
                self.assertEqual(self.browser.get(url).status_code, 404)
                self.assertEqual(self.browser.delete(url).status_code, 404)
        skill_url = reverse("project_skill", args=project)
        self.assertEqual(self.browser.post(skill_url, {
            "content": "Unauthorized edit", "version": skill.updated_at.isoformat(),
        }).status_code, 404)
        self.assertEqual(self.browser.post(reverse("update_bug_status", args=bug_args), {
            "action": "ready_ai",
        }).status_code, 404)
        for record in (document, self.plan_b, bug, skill):
            record.refresh_from_db()
        self.assertEqual(document.status, "draft")
        self.assertEqual(self.plan_b.status, "draft")
        self.assertEqual(bug.status, "reported")
        self.assertEqual(skill.content, original_content)
        self.assertContains(self.browser_b.get(reverse("download_project_skill", args=project)), original_content)

    def test_approved_bug_lesson_is_available_to_project_once(self):
        from .models import BugReport
        from .skill_service import get_project_lessons, save_bug_lesson

        bug = BugReport.objects.create(
            workspace=self.workspace_a, task=self.task_a, title="Example",
            status="resolved", lesson="Validate project ownership.",
        )
        self.assertTrue(save_bug_lesson(bug))
        self.assertFalse(save_bug_lesson(bug))
        self.assertEqual(
            get_project_lessons(self.workspace_a, self.problem_a).count(bug.lesson), 1,
        )
        self.assertNotIn(bug.lesson, get_project_lessons(self.workspace_b, self.problem_b))




    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    @patch("core.execution.run_ai_build")
    def test_build_saves_confirmed_files_and_enters_review(self, build):
        from .models import AIRun

        build.side_effect = lambda **args: successful_build(
            args["required_branch"], args["base_branch"],
        )
        self.task_a.status = "ready_ai"
        self.task_a.save(update_fields=["status"])
        self.browser.post(reverse("run_next_ai_task", args=[self.problem_a.pk]))
        self.task_a.refresh_from_db()
        self.assertEqual(self.task_a.status, "needs_human_check")
        run = AIRun.objects.get(task=self.task_a)
        self.assertEqual(run.changed_files, ["app.py"])
        self.assertEqual(run.status, "succeeded")
        self.assertContains(self.browser.get(reverse("task_board", args=[self.problem_a.pk])), "app.py")

    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    @patch("core.views.GITHUB_OWNER", "demo")
    @patch("core.views.GITHUB_REPO", "output")
    @patch("core.views.get_repository_info")
    @patch("core.views.bug_ci_status", return_value="Passed")
    @patch("core.views.get_pull_request_changes")
    @patch("core.ai_service.get_ai_response")
    @patch("core.ai_service.run_ai_build")
    def test_bug_fix_review_and_project_learning(self, build, summary, changes, ci, repository):
        from .models import AIRun, BugReport
        from .skill_service import get_project_lessons, save_bug_lesson

        old_lesson = "Check scope before changing a requirement."
        historical = BugReport.objects.create(
            workspace=self.workspace_a, task=self.task_a, title="Scope validation",
            status="resolved", lesson=old_lesson,
        )
        save_bug_lesson(historical)
        regression_test = {
            "filename": "core/test_scope.py", "status": "modified", "patch": "+    self.assertTrue(in_scope)",
        }
        changes.side_effect = [
            {"files": []}, {"files": [regression_test]},
            {"files": [regression_test], "head_sha": "a" * 40, "merged": False},
            {"files": [regression_test], "head_sha": "a" * 40, "merged": True},
        ]
        self.task_a.ai_branch = "ai/task-existing"
        self.task_a.pull_request_url = "https://github.com/demo/output/pull/7"
        self.task_a.status = "done"
        self.task_a.save(update_fields=["ai_branch", "pull_request_url", "status"])
        repository.side_effect = [{"default_branch": "main"}, {"default_branch": "release/current"}]
        bug = BugReport.objects.create(
            workspace=self.workspace_a, task=self.task_a, title="Example",
            status="ready_ai", actual_behavior="A request was misclassified.",
        )
        def proposed_fix(**args):
            result = successful_build(args["required_branch"], args["base_branch"])
            if args["base_branch"] == "release/current":
                result["tool_results"][-1]["result"]["html_url"] = "https://github.com/demo/output/pull/21"
            return result

        build.side_effect = proposed_fix
        summary.return_value = '{"diagnosis":"The matching rule was incomplete.","lesson":"Test matching rules."}'
        run_url = reverse("run_ai_bug", args=[self.problem_a.pk, bug.pk])
        review_url = reverse("review_bug_fix", args=[self.problem_a.pk, bug.pk])
        self.assertEqual(self.browser_b.post(run_url).status_code, 404)
        build.assert_not_called()
        self.browser.post(run_url)
        bug.refresh_from_db()
        self.assertEqual(bug.status, "needs_human_check")
        self.assertEqual(build.call_args.kwargs["base_branch"], "main")
        self.assertIn("Authorized Base Branch: main", str(build.call_args.kwargs["messages"]))
        self.assertIn(old_lesson, str(build.call_args.kwargs["messages"]))
        original_fix_branch, original_fix_pr = bug.ai_branch, bug.pull_request_url
        run = AIRun.objects.get(bug=bug)
        self.assertFalse(run.used_lessons)  # The mocked build does not contact the provider.
        self.assertEqual(run.status, "needs_human")
        self.assertIn("No qualifying regression test", run.summary)
        self.assertEqual(run.changed_files, ["app.py"])
        detail = self.browser.get(reverse("bug_detail", args=[self.problem_a.pk, bug.pk]))
        for evidence in (
            "The matching rule was incomplete.", "app.py", bug.ai_branch,
            bug.pull_request_url, "Test matching rules.", "Needs human", "Send Back",
        ):
            self.assertContains(detail, evidence)
        self.assertEqual(self.browser_b.post(review_url, {"action": "approve"}).status_code, 404)
        status_url = reverse("update_bug_status", args=[self.problem_a.pk, bug.pk])
        self.browser.post(status_url, {"action": "resolved"})
        self.browser.post(review_url, {"action": "approve"})
        bug.refresh_from_db()
        self.assertEqual(bug.status, "needs_human_check")
        self.browser.post(review_url, {"action": "send_back", "review_comment": "Handle empty input."})
        bug.refresh_from_db()
        self.assertEqual(bug.status, "sent_back")
        self.browser.post(run_url)
        bug.refresh_from_db()
        self.assertNotEqual(bug.ai_branch, original_fix_branch)
        self.assertNotEqual(bug.pull_request_url, original_fix_pr)
        self.assertEqual(build.call_args.kwargs["base_branch"], "release/current")
        self.assertIn("Authorized Base Branch: release/current", str(build.call_args.kwargs["messages"]))
        self.assertEqual(repository.call_count, 2)
        changes.assert_called_with(bug.pull_request_url, bug.ai_branch, allowed_bases=("release/current",))
        detail = self.browser.get(reverse("bug_detail", args=[self.problem_a.pk, bug.pk]))
        self.assertContains(detail, "core/test_scope.py")
        self.browser.post(review_url, {"action": "approve"})
        bug.refresh_from_db()
        self.assertEqual(bug.status, "needs_human_check")
        self.browser.post(review_url, {"action": "approve"})
        bug.refresh_from_db()
        self.assertEqual(bug.status, "resolved")
        approval = AIRun.objects.filter(bug=bug).latest("pk").steps.get(name="Bug fix approved")
        self.assertTrue(approval.outputs["ci_passed"])
        self.assertTrue(approval.outputs["lesson_saved"])
        self.assertIn("Test matching rules.", get_project_lessons(self.workspace_a, self.problem_a))

        self.task_a.status = "ready_ai"
        self.task_a.save(update_fields=["status"])
        with patch("core.execution.run_ai_build", side_effect=build.side_effect) as task_build:
            self.browser.post(reverse("run_ai_task", args=[self.problem_a.pk, self.task_a.pk]))
        self.assertIn("Test matching rules.", str(task_build.call_args.kwargs["messages"]))
        self.assertFalse(AIRun.objects.get(task=self.task_a).used_lessons)


def successful_build(branch, base):
    outcomes = {
        "list_files": {},
        "read_file": {},
        "create_branch": {},
        "commit_and_push": {"content": {"path": "app.py"}},
        "open_pull_request": {
            "head": {"ref": branch}, "base": {"ref": base}, "state": "open",
            "html_url": "https://github.com/demo/output/pull/10",
        },
    }
    return {
        "branch_name": branch, "base_branch": base,
        "final_answer": "A proposed change is ready for human review.",
        "total_tool_calls": len(outcomes),
        "tool_results": [
            {"tool": tool, "success": True, "result": result}
            for tool, result in outcomes.items()
        ],
    }


class ConcurrentClaimsTests(TransactionTestCase):
    def test_daily_budget_serializes_provider_admission_on_postgresql(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connection
        from .ai_service import MODEL_NAME, get_ai_response
        from .run_log import RunLimitReached, observe_run
        from .test_run_limits import completion

        if not connection.features.has_select_for_update:
            self.skipTest("Project row lock concurrency requires PostgreSQL.")
        workspace = Workspace.objects.create(name="Concurrent budget")
        client = ClientModel.objects.create(workspace=workspace, name="Client")
        problem = Problem.objects.create(workspace=workspace, client=client, daily_cost_limit="0.000056")
        start = Barrier(2)

        def attempt(_):
            try:
                start.wait(timeout=10)
                with observe_run(problem, None, "brainstorm", "", MODEL_NAME):
                    get_ai_response([{"role": "user", "content": "Explain project requirements."}])
            except RunLimitReached as error:
                return str(error)
            finally:
                connection.close()

        from django.test import override_settings
        with (
            override_settings(GEMINI_INPUT_USD_PER_MILLION="2", GEMINI_OUTPUT_USD_PER_MILLION="4"),
            patch("core.ai_service.GEMINI_API_KEY", "fixture-key"),
            patch("core.ai_service.requests.post", return_value=completion({"content": "Ready"})) as post,
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            reasons = list(pool.map(attempt, range(2)))
            post.assert_called_once()
        self.assertTrue(all("Daily project cost limit reached" in reason for reason in reasons))

    def test_only_one_thread_can_claim_a_project(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from django.db import connection
        from .execution import claim_execution

        workspace = Workspace.objects.create(name="Concurrent")
        client = ClientModel.objects.create(workspace=workspace, name="Client")
        problem = Problem.objects.create(workspace=workspace, client=client, description="Example")
        plan = TechnicalPlan.objects.create(workspace=workspace, problem=problem, status="approved")
        tasks = [
            Task.objects.create(
                workspace=workspace, technical_plan=plan, status="ready_ai",
                title=f"Task {number}", task_order=number,
            )
            for number in (1, 2)
        ]
        start = Barrier(2)

        def claim(task):
            try:
                start.wait(timeout=10)
                return bool(claim_execution(problem, task, "ready_ai"))
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(claim, tasks)), [False, True])


class AIProviderTests(SimpleTestCase):
    @patch("core.ai_service.GEMINI_API_KEY", "test-key")
    @patch("core.ai_service.requests.post")
    def test_daily_quota_response_is_not_retried(self, post):
        from .ai_service import AIQuotaExceeded, get_ai_response

        post.return_value.status_code = 429
        post.return_value.json.return_value = {"error": {"message": "Daily quota exhausted"}}
        with self.assertRaises(AIQuotaExceeded):
            get_ai_response([])
        post.assert_called_once()

    def test_git_writes_require_an_ai_branch(self):
        from .github_service import validate_ai_branch

        validate_ai_branch("ai/task-example")
        for branch in ("main", "dev", "ai/../../main"):
            with self.subTest(branch=branch), self.assertRaises(ValueError):
                validate_ai_branch(branch)

    @patch("core.ai_tools.commit_and_push")
    def test_native_dispatch_blocks_writes_outside_assigned_branch(self, commit):
        from .ai_tools import execute_tool

        for branch in ("main", "ai/another-task"):
            with self.subTest(branch=branch), self.assertRaises(ValueError):
                execute_tool("commit_and_push", {"branch_name": branch}, required_branch="ai/task-example")
        commit.assert_not_called()


    @patch("core.ai_service.GEMINI_API_KEY", "test-key")
    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool")
    def test_tool_loop_blocks_unauthorized_writes(self, execute, post):
        from .ai_service import run_ai_build

        request = {
            "id": "unauthorized-write",
            "function": {
                "name": "commit_and_push",
                "arguments": '{"branch_name":"main","file_path":"app.py"}',
            },
        }
        post.return_value.json.side_effect = [
            {"choices": [{"message": {"role": "assistant", "tool_calls": [request]}}]},
            {"choices": [{"message": {"role": "assistant", "content": "Finished."}}]},
        ]
        result = run_ai_build([], required_branch="ai/task-example")
        execute.assert_not_called()
        self.assertFalse(result["tool_results"][0]["success"])

    @patch("core.ai_service.GEMINI_API_KEY", "test-key")
    @patch("core.ai_service.requests.post")
    def test_tool_budget_is_enforced_before_dispatch(self, post):
        from .ai_service import run_ai_build

        post.return_value.json.return_value = {"choices": [{"message": {"tool_calls": [
            {"id": call_id, "function": {"name": "list_files", "arguments": "{}"}}
            for call_id in ("first", "second")
        ]}}]}
        with self.assertRaisesRegex(RuntimeError, "maximum tool-call limit"):
            run_ai_build([], max_tool_calls=1, required_branch="ai/task-example")
        post.assert_called_once()


    @patch("core.ai_service.GEMINI_API_KEY", "test-key")
    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool")
    def test_request_budget_stops_the_tool_loop(self, execute, post):
        from .ai_service import run_ai_build

        post.return_value.json.return_value = {"choices": [{"message": {
            "role": "assistant", "tool_calls": [{
                "id": "discovery",
                "function": {"name": "get_repository_info", "arguments": "{}"},
            }],
        }}]}
        execute.return_value = {}
        with self.assertRaisesRegex(RuntimeError, "Maximum Gemini requests"):
            run_ai_build([], max_requests=1, required_branch="ai/task-example")
        post.assert_called_once()

    @patch("core.ai_service.GEMINI_API_KEY", "test-key")
    @patch("core.ai_service.requests.post")
    @patch("core.ai_service.execute_tool", return_value={"files": ["README.md"]})
    def test_repeated_reads_reuse_native_result(self, execute, post):
        from .ai_service import run_ai_build

        post.return_value.json.side_effect = [
            {"choices": [{"message": {"role": "assistant", "tool_calls": [
                {"id": call_id, "function": {"name": "list_files", "arguments": arguments}},
            ]}}]}
            for call_id, arguments in (
                ("first", "{}"),
                ("repeat", '{"branch":"main","directory":""}'),
            )
        ] + [{"choices": [{"message": {"role": "assistant", "content": "README.md"}}]}]
        result = run_ai_build([], required_branch="ai/task-example")

        execute.assert_called_once()
        self.assertEqual(result["final_answer"], "README.md")
        self.assertEqual(result["total_tool_calls"], 2)
        last_messages = post.call_args.kwargs["json"]["messages"]
        self.assertEqual(last_messages[-1]["tool_call_id"], "repeat")
        self.assertIn("README.md", last_messages[-1]["content"])


class NavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.workspace = Workspace.objects.create(name="Navigation workspace")
        cls.member = User.objects.create_user(username="nav-member")
        WorkspaceMember.objects.create(workspace=cls.workspace, user=cls.member)
        cls.company = ClientModel.objects.create(workspace=cls.workspace, name="Navigation client")
        cls.project = cls.make_project("Approved project")
        cls.approve_requirements(cls.project)
        cls.plan = TechnicalPlan.objects.create(
            workspace=cls.workspace, problem=cls.project, status="approved",
        )
        BrainstormSession.objects.create(workspace=cls.workspace, problem=cls.project)
        cls.task = Task.objects.create(
            workspace=cls.workspace, technical_plan=cls.plan, title="Review task",
            status="needs_human_check", ai_branch="ai/task-review",
            pull_request_url="https://github.com/demo/output/pull/10",
        )
        cls.bug = BugReport.objects.create(
            workspace=cls.workspace, task=cls.task, title="Review bug",
            status="needs_human_check", ai_branch="ai/bug-review",
            pull_request_url="https://github.com/demo/output/pull/11",
        )
        cls.ai_run = AIRun.objects.create(
            workspace=cls.workspace, problem=cls.project, task=cls.task, run_type="build", status="succeeded",
        )

    @classmethod
    def make_project(cls, description):
        return Problem.objects.create(workspace=cls.workspace, client=cls.company, description=description)

    @classmethod
    def approve_requirements(cls, problem):
        document = RequirementDocument.objects.create(
            workspace=cls.workspace, problem=problem, status="approved",
        )
        RequirementVersion.objects.create(workspace=cls.workspace, document=document, version_number=1)

    def setUp(self):
        self.client.force_login(self.member)

    def url(self, name, *args):
        return reverse(name, args=[self.project.pk, *args])

    def assert_link(self, response, url, label):
        self.assertContains(response, f'href="{url}">{label}</a>')

    def test_continue_project_routes_to_each_available_stage(self):
        new = self.make_project("New project")
        brainstormed = self.make_project("Brainstormed project")
        session = BrainstormSession.objects.create(workspace=self.workspace, problem=brainstormed)
        BrainstormMessage.objects.create(
            workspace=self.workspace, session=session, sender="consultant", message="Project idea.",
        )
        planned = self.make_project("Requirements approved")
        self.approve_requirements(planned)
        other_workspace = Workspace.objects.create(name="Unrelated workspace")
        other_company = ClientModel.objects.create(workspace=other_workspace, name="Unrelated client")
        unrelated = Problem.objects.create(workspace=other_workspace, client=other_company, description="Private")
        response = self.client.get(reverse("problems"))
        for project, route in (
            (new, "brainstorm"), (brainstormed, "requirements"),
            (planned, "technical_plan"), (self.project, "task_board"),
        ):
            self.assert_link(response, reverse(route, args=[project.pk]), "Continue Project")
        self.assert_link(response, self.url("task_board"), "View Task Board")
        self.assertNotContains(response, reverse("brainstorm", args=[unrelated.pk]))
        self.assertContains(response, "View Task Board", count=1)

    def test_shared_navigation_and_board_shortcuts(self):
        destinations = (
            "brainstorm", "requirements", "technical_plan", "task_board",
            "bug_reports", "project_skill", "run_history", "project_report",
        )
        for name in destinations:
            with self.subTest(name=name):
                response = self.client.get(self.url(name))
                self.assertContains(response, 'aria-label="Project navigation"')
                for destination in destinations:
                    self.assertContains(response, f'href="{self.url(destination)}"')
                self.assert_link(response, reverse("ai_settings"), "AI Settings")
                self.assert_link(response, reverse("problems"), "Back to Client Problems")
                if name in ("brainstorm", "requirements", "technical_plan"):
                    self.assert_link(response, self.url("task_board"), "Go to Task Board")

    def test_early_project_displays_prerequisites_without_redirecting_links(self):
        project = self.make_project("Early project")
        response = self.client.get(reverse("bug_reports", args=[project.pk]))
        self.assertContains(response, "Task Board · Pending approval")
        self.assertContains(response, "Technical Plan · Pending approval")
        self.assertNotContains(response, reverse("task_board", args=[project.pk]))
        self.assertNotContains(response, "Choose a task to report a bug")

    def test_each_task_status_has_a_report_bug_link(self):
        tasks = [self.task]
        for status, _ in Task.STATUS_CHOICES:
            if status != self.task.status:
                tasks.append(Task.objects.create(
                    workspace=self.workspace, technical_plan=self.plan, title=status, status=status,
                ))
        response = self.client.get(self.url("task_board"))
        for task in tasks:
            self.assertContains(response, f'href="{self.url("report_bug", task.pk)}"')
        report = self.client.get(self.url("report_bug", self.task.pk))
        self.assertContains(report, 'aria-label="Project navigation"')
        self.assert_link(self.client.get(self.url("bug_reports")), self.url("task_board"), "Choose a task to report a bug")

    def test_login_links_to_signup_only_when_enabled(self):
        self.client.logout()
        with override_settings(SIGNUP_ENABLED=True):
            self.assert_link(self.client.get(reverse("login")), reverse("signup"), "Create Account")
        with override_settings(SIGNUP_ENABLED=False):
            self.assertNotContains(self.client.get(reverse("login")), reverse("signup"))

    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    @patch("core.views.get_pull_request_changes")
    def test_review_links_precede_approval_and_support_return_navigation(self, changes):
        changes.return_value = {
            "number": 10, "branch": "ai/task-review", "base": "main", "files": [],
        }
        for originating, origin_args, route, item in (
            ("task_board", (), "task_changes", self.task),
            ("bug_detail", (self.bug.pk,), "bug_changes", self.bug),
        ):
            with self.subTest(route=route):
                source = self.url(originating, *origin_args)
                target = self.url(route, item.pk)
                page = self.client.get(source)
                self.assert_link(page, target, "View Changes")
                self.assertLess(
                    page.content.index(f'href="{target}"'.encode()),
                    page.content.index(b'value="approve"'),
                )
                self.assert_link(self.client.get(target), source, "Back to review")
        bug_list = self.client.get(self.url("bug_reports"))
        self.assertContains(bug_list, self.url("bug_detail", self.bug.pk))
        self.assert_link(self.client.get(self.url("run_history")), self.url("run_detail", self.ai_run.pk), f"View Run {self.ai_run.pk}")
        self.assert_link(self.client.get(self.url("run_detail", self.ai_run.pk)), self.url("run_history"), "Back to Run Logs")
