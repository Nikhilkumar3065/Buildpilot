from types import SimpleNamespace
from unittest.mock import patch

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .github_service import (
    PullRequestChangesError, bug_ci_status, changed_regression_tests, get_pull_request_changes,
    open_pull_request, update_pull_request_summary,
)
from .models import BugReport, Client, Problem, Task, TechnicalPlan, Workspace, WorkspaceMember


PR_URL = "https://github.com/demo/output/pull/7"
TASK_BRANCH = "ai/task-fixture"
BUG_BRANCH = "ai/bug-fixture"


def metadata(branch=TASK_BRANCH, base="main", count=1, head_repo="demo/output"):
    return {
        "number": 7, "changed_files": count,
        "head": {"ref": branch, "repo": {"full_name": head_repo}},
        "base": {"ref": base, "repo": {"full_name": "demo/output"}},
    }


def response(body=None, *, status=200, headers=None, more=False):
    return SimpleNamespace(
        status_code=status, json=lambda: body, headers=headers or {},
        links={"next": {"url": "https://untrusted.invalid/next"}} if more else {},
    )


def changed_file(**values):
    return {
        "filename": "src/example.py", "status": "modified", "additions": 1, "deletions": 1,
        "changes": 2, "patch": "@@ -1 +1 @@\n-old value\n+new value", **values,
    }


class PullRequestEvidenceTests(SimpleTestCase):
    @patch("core.github_service.get_github_headers", return_value={})
    @patch("core.github_service._read_pr_json")
    def test_regression_ci_requires_the_current_head_and_a_successful_test_step(self, read, headers):
        head = "a" * 40
        changes = {"head_sha": head, "branch": BUG_BRANCH}
        workflow_run = {
            "id": 7, "run_attempt": 1, "head_sha": "b" * 40, "head_branch": BUG_BRANCH,
            "event": "pull_request", "status": "completed", "conclusion": "success",
        }
        read.return_value = ({"workflow_runs": [workflow_run]}, False)
        self.assertIn("No regression workflow result", bug_ci_status(changes))
        workflow_run["head_sha"] = head
        for conclusion in ("skipped", "failure", None, "success"):
            with self.subTest(conclusion=conclusion):
                read.side_effect = [(read.return_value[0], False), ({
                    "jobs": [{"name": "Regression tests", "conclusion": "success", "steps": [
                        {"name": "Run regression tests", "conclusion": conclusion},
                    ]}],
                }, False)]
                self.assertEqual(bug_ci_status(changes) == "Passed", conclusion == "success")

    @patch("core.github_service.GITHUB_OWNER", "demo")
    @patch("core.github_service.GITHUB_REPO", "output")
    @patch("core.github_service.get_github_headers", return_value={})
    @patch("core.github_service._read_pr_json")
    @patch("core.github_service.requests.patch")
    def test_rework_updates_the_saved_open_pull_request_body(self, update, read, headers):
        read.return_value = ({**metadata(), "state": "open"}, False)
        update.return_value.status_code = 200
        update_pull_request_summary(PR_URL, TASK_BRANCH, summary="Update validation.", risk="medium")
        self.assertIn("/repos/demo/output/pulls/7", update.call_args.args[0])
        self.assertIn("Update validation.", update.call_args.kwargs["json"]["body"])
        self.assertIn("Risk level:** medium", update.call_args.kwargs["json"]["body"])

    @patch("core.github_service.get_github_headers", return_value={})
    @patch("core.github_service.requests.post")
    def test_summary_and_risk_are_validated_and_sent_to_github(self, post, headers):
        for summary, risk in (("", "low"), ("Fix a boundary check.", "critical"), (None, "medium")):
            with self.subTest(summary=summary, risk=risk), self.assertRaises(ValueError):
                open_pull_request(TASK_BRANCH, "Fix scope", "", summary=summary, risk=risk)
        post.assert_not_called()
        open_pull_request(TASK_BRANCH, "Fix scope", "Test coverage added.", summary="Fix a boundary check.", risk="medium")
        body = post.call_args.kwargs["json"]["body"]
        self.assertIn("Fix a boundary check.", body)
        self.assertIn("Risk level:** medium", body)

    def test_only_added_or_updated_nonempty_python_tests_qualify(self):
        files = [
            {"filename": "core/tests.py", "status": "modified", "patch": "+    self.assertTrue(valid)"},
            {"filename": "tests/test_scope.py", "status": "added", "patch": "+def test_scope():"},
            {"filename": "tests/test_removed.py", "status": "removed", "patch": "-def test_scope():"},
            {"filename": "tests/test_renamed.py", "status": "renamed", "patch": "+def test_scope():"},
            {"filename": "tests/test_empty.py", "status": "added", "patch": "+\n+# comments only"},
            {"filename": "docs/test_scope.md", "status": "added", "patch": "+Regression test notes."},
        ]
        self.assertEqual(changed_regression_tests(files), ["core/tests.py", "tests/test_scope.py"])


@patch("core.github_service.GITHUB_TOKEN", "fixture-token")
@patch("core.github_service.GITHUB_OWNER", "demo")
@patch("core.github_service.GITHUB_REPO", "output")
@patch("core.github_service.requests.get")
class ChangesServiceTests(SimpleTestCase):
    def test_pagination_totals_rename_and_fixed_host(self, get):
        get.side_effect = [
            response(metadata(count=2)),
            response([changed_file(status="renamed", previous_filename="old.py")], more=True),
            response([changed_file(filename="deleted.py", status="removed", additions=0, patch=None)]),
        ]
        result = get_pull_request_changes(PR_URL, TASK_BRANCH)
        self.assertEqual((result["file_count"], result["additions"], result["deletions"]), (2, 1, 2))
        self.assertFalse(result["truncated"])
        self.assertEqual(result["files"][0]["previous_filename"], "old.py")
        self.assertEqual(result["files"][0]["changes"], 2)
        self.assertNotIn("patch", result["files"][1])
        self.assertEqual(get.call_args.args[0], "https://api.github.com/repos/demo/output/pulls/7/files")
        self.assertEqual(get.call_args.kwargs["params"], {"per_page": 100, "page": 2})
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_invalid_repository_or_branch_is_rejected_before_files_request(self, get):
        for url in (
            "https://github.com/demo/private/pull/7", "https://not-github.invalid/demo/output/pull/7",
            "https://github.com/demo/output/pull/0",
        ):
            with self.subTest(url=url), self.assertRaisesRegex(PullRequestChangesError, "invalid"):
                get_pull_request_changes(url, TASK_BRANCH)
        with self.assertRaisesRegex(PullRequestChangesError, "No pull request"):
            get_pull_request_changes("", TASK_BRANCH)
        with self.assertRaisesRegex(PullRequestChangesError, "no valid assigned AI branch"):
            get_pull_request_changes(PR_URL, "main")
        get.assert_not_called()
        for data, message in (
            (metadata(head_repo="other/output"), "configured repository"),
            (metadata(branch="ai/another-task"), "branches"),
            (metadata(base="ai/unrelated"), "branches"),
        ):
            get.reset_mock()
            get.return_value = response(data)
            with self.subTest(data=data), self.assertRaisesRegex(PullRequestChangesError, message):
                get_pull_request_changes(PR_URL, TASK_BRANCH)
            get.assert_called_once()

    def test_truncation_is_reported(self, get):
        get.side_effect = [
            response(metadata(count=200)),
            response([changed_file(patch="+x" * 10_000)], more=True),
        ]
        with patch("core.github_service.PR_FILE_PAGE_LIMIT", 1):
            result = get_pull_request_changes(PR_URL, TASK_BRANCH)
        self.assertTrue(result["truncated"])
        self.assertTrue(result["files"][0]["patch_truncated"])
        self.assertEqual(len(result["files"][0]["patch"]), 10_000)

    def test_provider_errors_are_sanitized(self, get):
        for item, message in (
            (response(status=401), "authorize"),
            (response(status=403, headers={"X-RateLimit-Remaining": "0"}), "rate limiting"),
            (response(status=404), "unavailable"),
            (response(status=500), "could not return"),
            (requests.Timeout("fixture-token"), "too long"),
        ):
            with self.subTest(message=message):
                get.side_effect = item if isinstance(item, Exception) else None
                get.return_value = item
                with self.assertRaisesRegex(PullRequestChangesError, message) as raised:
                    get_pull_request_changes(PR_URL, TASK_BRANCH)
                self.assertNotIn("fixture-token", str(raised.exception))


@patch("core.github_service.GITHUB_TOKEN", "fixture-token")
@patch("core.github_service.GITHUB_OWNER", "demo")
@patch("core.github_service.GITHUB_REPO", "output")
@patch("core.github_service.requests.get")
class ChangesViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        workspace = Workspace.objects.create(name="Demo workspace")
        other_workspace = Workspace.objects.create(name="Other workspace")
        users = get_user_model().objects
        cls.member = users.create_user(username="changes-member")
        cls.other_member = users.create_user(username="changes-outsider")
        WorkspaceMember.objects.create(workspace=workspace, user=cls.member)
        WorkspaceMember.objects.create(workspace=other_workspace, user=cls.other_member)
        client = Client.objects.create(workspace=workspace, name="Demo client")
        cls.problem = Problem.objects.create(workspace=workspace, client=client, description="Demo project")
        plan = TechnicalPlan.objects.create(workspace=workspace, problem=cls.problem, status="approved")
        cls.task = Task.objects.create(
            workspace=workspace, technical_plan=plan, title="Demo task",
            ai_branch=TASK_BRANCH, pull_request_url=PR_URL, status="needs_human_check",
        )
        cls.bug = BugReport.objects.create(
            workspace=workspace, task=cls.task, title="Demo bug",
            ai_branch=BUG_BRANCH, pull_request_url=PR_URL, status="needs_human_check",
        )

    def setUp(self):
        self.client.force_login(self.member)
        self.task_url = reverse("task_changes", args=[self.problem.pk, self.task.pk])
        self.bug_url = reverse("bug_changes", args=[self.problem.pk, self.bug.pk])

    def test_task_view_escapes_diff_and_preserves_review_controls(self, get):
        get.side_effect = [
            response({**metadata(), "body": "## Summary\nReject blank input.\n\n**Risk level:** medium\n\nDetails"}),
            response([changed_file(filename="<img src=x>", patch="-old\n+<script>alert(1)</script>")]),
        ]
        page = self.client.get(self.task_url)
        for fragment in (
            "Demo project", "Demo task", "Pull request #7", "1 added line", "1 deleted line",
            "Reject blank input.", "Risk level", "medium",
            'class="added"', 'class="removed"', "&lt;img src=x&gt;", "&lt;script&gt;",
        ):
            self.assertContains(page, fragment)
        self.assertNotContains(page, "<script>alert(1)</script>")
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "needs_human_check")
        board = self.client.get(reverse("task_board", args=[self.problem.pk]))
        for fragment in (self.task_url, "View Changes", "Approve", "Send Back", PR_URL):
            self.assertContains(board, fragment)

    def test_bug_view_accepts_existing_task_base_and_shows_missing_patch(self, get):
        bug_pr = metadata(branch=BUG_BRANCH, base=TASK_BRANCH)
        bug_pr["head"]["sha"] = "a" * 40
        workflow = {
            "id": 7, "run_attempt": 1, "head_sha": "a" * 40, "head_branch": BUG_BRANCH,
            "event": "pull_request", "status": "completed", "conclusion": "success",
        }
        get.side_effect = [
            response(bug_pr),
            response([changed_file(filename="binary.dat", patch=None)]),
            response({"workflow_runs": [workflow]}),
            response({"jobs": [{"name": "Regression tests", "conclusion": "success", "steps": [
                {"name": "Run regression tests", "conclusion": "success"},
            ]}]}),
        ]
        page = self.client.get(self.bug_url)
        for fragment in ("Demo bug", BUG_BRANCH, TASK_BRANCH, "binary.dat", "did not provide a text diff"):
            self.assertContains(page, fragment)
        self.assertContains(page, "Regression CI &middot; Passed")
        self.assertContains(page, "Awaiting GitHub merge")
        detail = self.client.get(reverse("bug_detail", args=[self.problem.pk, self.bug.pk]))
        self.assertContains(detail, self.bug_url)
        self.assertContains(detail, "Approve Fix")
        get.assert_called()
        self.bug.refresh_from_db()
        self.assertEqual(self.bug.status, "needs_human_check")

    def test_cross_workspace_requests_make_no_github_calls(self, get):
        self.client.force_login(self.other_member)
        self.assertEqual(self.client.get(self.task_url).status_code, 404)
        self.assertEqual(self.client.get(self.bug_url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.task_url).status_code, 302)
        get.assert_not_called()

    def test_github_failure_leaves_a_link_back_to_review(self, get):
        get.return_value = response(status=500)
        page = self.client.get(self.task_url)
        self.assertContains(page, "GitHub could not return changes")
        self.assertContains(page, reverse("task_board", args=[self.problem.pk]))

    def test_empty_file_list_is_explained(self, get):
        get.side_effect = [response(metadata(count=0)), response([])]
        self.assertContains(self.client.get(self.task_url), "GitHub returned no changed files")
