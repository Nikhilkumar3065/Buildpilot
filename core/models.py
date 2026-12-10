from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.contrib.auth.models import User


# Workspace
class Workspace(models.Model):
    name = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# Workspace Members
class WorkspaceMember(models.Model):
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='members'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='workspace_memberships'
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('workspace', 'user')

    def __str__(self):
        return f"{self.user.username} - {self.workspace.name}"


# Clients
class Client(models.Model):
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='clients'
    )
    name = models.CharField(max_length=150)
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# Client Problems
class Problem(models.Model):
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='problems'
    )
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='problems'
    )
    description = models.TextField()
    daily_cost_limit = models.DecimalField(
        max_digits=12, decimal_places=6, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.000001"))],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Problem for {self.client.name}"


# Brainstorming Sessions
class BrainstormSession(models.Model):
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='brainstorm_sessions'
    )
    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='brainstorm_sessions'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Brainstorming - {self.problem.client.name}"


# Brainstorming Messages
class BrainstormMessage(models.Model):

    SENDER_CHOICES = [
        ('consultant', 'Consultant'),
        ('ai', 'AI'),
    ]

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='brainstorm_messages'
    )
    session = models.ForeignKey(
        BrainstormSession,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.CharField(
        max_length=20,
        choices=SENDER_CHOICES
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.message[:50]}"


# Requirements Document
class RequirementDocument(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('approved', 'Approved by client'),
    ]

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='requirement_documents'
    )
    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='requirement_documents'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Requirements - {self.problem.client.name}"


# Requirements Document Versions
class RequirementVersion(models.Model):

    document = models.ForeignKey(
        RequirementDocument,
        on_delete=models.CASCADE,
        related_name='versions'
    )
    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='requirement_versions'
    )
    version_number = models.PositiveIntegerField()

    problem_statement = models.TextField()
    users = models.TextField()
    must_do = models.TextField()
    must_not_do = models.TextField()
    success_criteria = models.TextField()
    open_questions = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('document', 'version_number')
        ordering = ['-version_number']

    def __str__(self):
        return f"Version {self.version_number}"
class TechnicalPlan(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('approved', 'Approved'),
    ]

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE
    )

    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE
    )

    content = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Technical Plan - {self.problem}"

class Task(models.Model):

    STATUS_CHOICES = [
        ('backlog', 'Backlog'),
        ('ready_ai', 'Ready for AI'),
        ('ai_building', 'AI Building'),
        ('needs_human_check', 'Needs Human Check'),
        ('done', 'Done'),
        ('sent_back', 'Sent Back'),
    ]

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE
    )

    technical_plan = models.ForeignKey(
        TechnicalPlan,
        on_delete=models.CASCADE,
        related_name='tasks'
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField()

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='backlog'
    )

    task_order = models.PositiveIntegerField(
        default=1
    )

    # Human review feedback
    review_comment = models.TextField(
        blank=True,
        default=''
    )

    # Human review timestamp
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )
    send_back_count = models.PositiveIntegerField(default=0)
        # AI-generated GitHub branch
    ai_branch = models.CharField(
        max_length=255,
        blank=True,
        default=''
    )

    # GitHub pull request URL
    pull_request_url = models.URLField(
        blank=True,
        default=''
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title

# Bug Reports
class BugReport(models.Model):

    STATUS_CHOICES = [
        ('reported', 'Reported'),
        ('ready_ai', 'Ready for AI'),
        ('ai_fixing', 'AI Fixing'),
        ('needs_human_check', 'Needs Human Check'),
        ('resolved', 'Resolved'),
        ('sent_back', 'Sent Back'),
    ]

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name='bug_reports'
    )

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='bug_reports'
    )

    title = models.CharField(
        max_length=200
    )

    steps_to_reproduce = models.TextField()

    expected_behavior = models.TextField()

    actual_behavior = models.TextField()

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='reported'
    )

    # AI-generated bug diagnosis
    ai_diagnosis = models.TextField(
        blank=True,
        default=''
    )

    # AI-generated bug fix branch
    ai_branch = models.CharField(
        max_length=255,
        blank=True,
        default=''
    )

    # GitHub pull request for the bug fix
    pull_request_url = models.URLField(
        blank=True,
        default=''
    )

    # Human review feedback
    review_comment = models.TextField(
        blank=True,
        default=''
    )

    # Lesson learned from the bug
    lesson = models.TextField(
        blank=True,
        default=''
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    resolved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
class ProjectSkill(models.Model):

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name="project_skills"
    )

    problem = models.OneToOneField(
        Problem,
        on_delete=models.CASCADE,
        related_name="project_skill"
    )

    content = models.TextField(
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Project Skill - {self.problem_id}"

class WorkspaceAISettings(models.Model):
    workspace = models.OneToOneField(Workspace, on_delete=models.CASCADE, related_name="ai_settings")
    reviewer = models.ForeignKey(WorkspaceMember, null=True, blank=True, on_delete=models.SET_NULL)
    max_total_tokens = models.PositiveIntegerField(
        default=250_000, validators=[MinValueValidator(1), MaxValueValidator(10_000_000)],
    )
    max_estimated_cost = models.DecimalField(
        max_digits=12, decimal_places=6, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.000001"))],
    )
    max_tool_calls = models.PositiveSmallIntegerField(
        default=20, validators=[MinValueValidator(1), MaxValueValidator(20)],
    )


class AIRun(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE)
    task = models.ForeignKey(Task, null=True, blank=True, on_delete=models.SET_NULL)
    bug = models.ForeignKey(BugReport, null=True, blank=True, on_delete=models.SET_NULL)
    run_type = models.CharField(max_length=16)
    model = models.CharField(max_length=80)
    status = models.CharField(max_length=16, default="running")
    branch = models.CharField(max_length=255, blank=True)
    pull_request_url = models.URLField(blank=True)
    summary = models.TextField(blank=True)
    changed_files = models.JSONField(default=list)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)
    duration_ms = models.PositiveIntegerField(default=0)
    tool_call_count = models.PositiveIntegerField(default=0)
    used_lessons = models.BooleanField(default=False)
    limits = models.JSONField(default=dict, blank=True)
    usage = models.JSONField(default=dict, blank=True)
    limit_reason = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ["-id"]


class LessonUse(models.Model):
    run = models.ForeignKey(AIRun, related_name="lesson_uses", on_delete=models.CASCADE)
    origin_bug = models.ForeignKey(BugReport, related_name="lesson_uses", on_delete=models.CASCADE)
    delivered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("run", "origin_bug"), name="unique_lesson_use_per_run"),
        ]


class AIRunStep(models.Model):
    run = models.ForeignKey(AIRun, related_name="steps", on_delete=models.CASCADE)
    actor = models.CharField(max_length=16)
    name = models.CharField(max_length=80)
    inputs = models.JSONField(default=dict)
    outputs = models.JSONField(default=dict)
    success = models.BooleanField()
    error = models.CharField(max_length=120, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    duration_ms = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["id"]
