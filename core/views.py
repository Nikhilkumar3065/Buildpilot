from .ai_service import AIProviderError, AIQuotaExceeded, MAX_PROVIDER_RETRIES, MODEL_NAME
from .run_log import (
    TOKEN_FIELDS, RunLimitReached, daily_usage, model_pricing, observe_run, record_step, select_run_lessons, utc_day,
)
from time import monotonic
import json
import markdown
import bleach
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LoginView
from django.contrib.auth import login
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse, HttpResponseForbidden
from django.urls import reverse
from django.db.models import Avg, Count, Exists, F, Max, OuterRef, Q, Subquery, Sum
from django.contrib.auth.decorators import login_required
from .execution import claim_execution, execute_task, notify_reviewer, ready_tasks
from .skill_service import (
    approved_project_lessons, get_project_skill, lesson_blocks, save_bug_lesson,
)
import requests
from uuid import uuid4
from .github_service import (
    GITHUB_API_URL,
    GITHUB_OWNER,
    GITHUB_REPO,
    PullRequestChangesError,
    bug_ci_status,
    changed_regression_tests,
    get_github_headers,
    get_pull_request_changes,
    get_repository_info,
    pull_request_number,
    validate_ai_branch,
    validate_git_branch,
)
from .forms import (
    ClientForm, ProblemForm, ProjectDailyCostForm, RequirementForm, TechnicalPlanForm, BugReportForm,
    WorkspaceAISettingsForm,
)
from .models import (
    Client,
    Problem,
    RequirementDocument,
    Workspace,
    WorkspaceMember,
    BrainstormSession,
    BrainstormMessage,
    RequirementVersion,
    TechnicalPlan,
    Task,
    BugReport,
    ProjectSkill,
    AIRun,
    WorkspaceAISettings,
    AIRunStep,
)

from .ai_service import ( get_ai_response,generate_technical_plan,generate_tasks_from_plan,run_ai_bug_fix)
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.contrib import messages
from django.views.decorators.http import require_POST, require_http_methods

# Availability flags for links on authorized project pages.
PROJECT_PAGE_FLAGS = {
    "board_available": Exists(TechnicalPlan.objects.filter(
        problem_id=OuterRef("pk"), workspace_id=OuterRef("workspace_id"), status="approved",
    )),
    "reportable_tasks": Exists(Task.objects.filter(
        workspace_id=OuterRef("workspace_id"), technical_plan__workspace_id=OuterRef("workspace_id"),
        technical_plan__problem_id=OuterRef("pk"), technical_plan__status="approved",
    )),
    "plan_available": Exists(RequirementVersion.objects.filter(
        workspace_id=OuterRef("workspace_id"), document__workspace_id=OuterRef("workspace_id"),
        document__problem_id=OuterRef("pk"), document__status="approved",
    )),
}


class WorkspaceLoginView(LoginView):
    template_name = "core/login.html"

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "signup_enabled": settings.SIGNUP_ENABLED}


def signup(request):
    if not settings.SIGNUP_ENABLED:
        return HttpResponseForbidden("Account registration is closed for this demonstration.")

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        workspace_name = request.POST.get('workspace_name', '').strip()

        if form.is_valid() and workspace_name:
            with transaction.atomic():
                user = form.save()

                workspace = Workspace.objects.create(
                    name=workspace_name
                )

                WorkspaceMember.objects.create(
                    workspace=workspace,
                    user=user
                )

            login(request, user)
            return redirect('home')

    else:
        form = UserCreationForm()

    return render(request, 'core/signup.html', {
        'form': form
    })

@login_required
def home(request):
    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    return render(request, 'core/home.html', {
        'workspace': membership.workspace if membership else None
    })
@login_required
@require_http_methods(["GET", "POST"])
def ai_settings(request):
    workspace = get_bug_workspace(request)
    if not workspace:
        return HttpResponseForbidden("Workspace membership is required.")

    current = WorkspaceAISettings.objects.filter(workspace=workspace).first()
    projects = Problem.objects.filter(workspace=workspace, client__workspace=workspace).select_related("client")
    project_id = request.POST.get("project") if request.method == "POST" else request.GET.get("project")
    if project_id and not project_id.isdecimal():
        return HttpResponseForbidden("Invalid project selection.")
    project = get_object_or_404(projects, pk=project_id) if project_id else projects.first()
    edit_project = request.method == "POST" and request.POST.get("action") == "daily_cost"
    daily_form = None
    spent = remaining = None
    unpriced = 0
    if project:
        saved_limit = project.daily_cost_limit
        daily_form = ProjectDailyCostForm(request.POST if edit_project else None, instance=project)
        if edit_project and project_id and daily_form.is_valid():
            projects.filter(pk=project.pk).update(daily_cost_limit=daily_form.cleaned_data["daily_cost_limit"])
            messages.success(request, "Project daily AI cost limit saved.")
            return redirect(f"{reverse('ai_settings')}?project={project.pk}")
        spent, unpriced = daily_usage(project, utc_day())
        if saved_limit is not None:
            remaining = max(saved_limit - spent, 0)
    form = WorkspaceAISettingsForm(
        request.POST if request.method == "POST" and not edit_project else None,
        instance=current or WorkspaceAISettings(workspace=workspace),
    )
    if request.method == "POST" and not edit_project and form.is_valid():
        WorkspaceAISettings.objects.update_or_create(workspace=workspace, defaults=form.cleaned_data)
        messages.success(request, "AI Settings saved.")
        return redirect("ai_settings")

    return render(request, "core/ai_settings.html", {
        "workspace": workspace, "form": form, "pricing": model_pricing(),
        "projects": projects, "project": project, "daily_form": daily_form,
        "daily_spent": spent, "daily_remaining": remaining, "unpriced_runs": unpriced,
    })


@login_required
def clients(request):
    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return redirect('signup')

    workspace = membership.workspace

    if request.method == 'POST':
        form = ClientForm(request.POST)

        if form.is_valid():
            client = form.save(commit=False)
            client.workspace = workspace
            client.save()
            return redirect('clients')
    else:
        form = ClientForm()

    client_list = Client.objects.filter(workspace=workspace)

    return render(request, 'core/clients.html', {
        'form': form,
        'clients': client_list
    })


@login_required
def problems(request):
    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return redirect('signup')

    workspace = membership.workspace

    if request.method == 'POST':
        form = ProblemForm(request.POST)
        form.fields['client'].queryset = Client.objects.filter(
            workspace=workspace
        )

        if form.is_valid():
            problem = form.save(commit=False)
            problem.workspace = workspace
            problem.save()
            return redirect('problems')
    else:
        form = ProblemForm()
        form.fields['client'].queryset = Client.objects.filter(
            workspace=workspace
        )

    problem_list = Problem.objects.filter(workspace=workspace).select_related("client").annotate(
        **PROJECT_PAGE_FLAGS,
        has_requirements=Exists(RequirementDocument.objects.filter(
            problem_id=OuterRef("pk"), workspace_id=OuterRef("workspace_id"),
        )),
        has_brainstorm_input=Exists(BrainstormMessage.objects.filter(
            session__problem_id=OuterRef("pk"), session__workspace_id=OuterRef("workspace_id"),
            workspace_id=OuterRef("workspace_id"), sender="consultant",
        )),
    )

    return render(request, 'core/problems.html', {
        'form': form,
        'problems': problem_list
    })

@login_required
def brainstorm(request, problem_id):
    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return redirect('signup')

    workspace = membership.workspace

    # Only allow access to problems in this workspace
    problem = Problem.objects.annotate(**PROJECT_PAGE_FLAGS).filter(
        id=problem_id,
        workspace=workspace
    ).select_related('client').first()

    if not problem:
        return redirect('problems')

    with transaction.atomic():
        Problem.objects.select_for_update().get(pk=problem.pk, workspace=workspace)
        session, created = BrainstormSession.objects.get_or_create(
            workspace=workspace, problem=problem,
        )
    draft = ""
    should_reply = created and request.method == "GET"

    if request.method == "POST":
        is_retry = request.POST.get("action") == "retry"
        submitted = request.POST.get("message", "")
        text = submitted.strip()
        expected = request.POST.get("latest_message")
        with transaction.atomic():
            BrainstormSession.objects.select_for_update().get(pk=session.pk)
            latest = session.messages.order_by("-pk").first()
            latest_id = str(latest.pk) if latest else ""
            if expected is not None and expected != latest_id:
                if not is_retry and text and (not latest or latest.message != text):
                    draft = submitted
                    messages.warning(request, "The conversation changed. Review your message and send it again.")
            elif is_retry:
                should_reply = latest is None or latest.sender == "consultant"
            elif text:
                if not latest or latest.sender != "consultant" or latest.message != text:
                    BrainstormMessage.objects.create(
                        workspace=workspace, session=session, sender="consultant", message=text,
                    )
                should_reply = True

    if should_reply:
        history = list(session.messages.order_by("pk"))
        if not history or history[-1].sender == "consultant":
            try:
                with observe_run(problem, None, "brainstorm", "", MODEL_NAME):
                    reply = get_ai_response(brainstorm_prompt(problem, history))
                with transaction.atomic():
                    BrainstormSession.objects.select_for_update().get(pk=session.pk)
                    latest_id = session.messages.order_by("-pk").values_list("pk", flat=True).first()
                    if latest_id == (history[-1].pk if history else None):
                        BrainstormMessage.objects.create(
                            workspace=workspace, session=session, sender="ai", message=reply,
                        )
            except (AIProviderError, RunLimitReached) as error:
                messages.error(request, str(error))
            except Exception:
                messages.error(request, "BuildPilot could not save an AI reply. Please try again.")

    if request.method == "POST" and not draft:
        return redirect("brainstorm", problem_id=problem.pk)

    history = list(session.messages.order_by("pk"))
    latest = history[-1] if history else None
    return render(request, "core/brainstorm.html", {
        "problem": problem,
        "session": session,
        "chat_messages": history,
        "latest_message": latest.pk if latest else "",
        "can_retry": latest is None or latest.sender == "consultant",
        "draft": draft,
    })


def brainstorm_prompt(problem, history):
    context = f"Client: {problem.client.name}. Client problem: {problem.description}"
    if not history:
        context += " Start the conversation with one important question."
    prompt = [
        {
            "role": "system",
            "content": "You are a BuildPilot software consultant. Ask one clear question at a time and suggest practical ideas.",
        },
        {
            "role": "user",
            "content": context,
        },
    ]
    prompt.extend({
        "role": "assistant" if item.sender == "ai" else "user",
        "content": item.message,
    } for item in history)
    return prompt


class BrainstormingRequired(ValueError):
    pass


def generate_requirements_content(problem):
    session = problem.brainstorm_sessions.filter(workspace_id=problem.workspace_id).order_by(
        '-created_at'
    ).first()

    if not session or not session.messages.exists():
        raise BrainstormingRequired

    conversation = "\n".join([
        f"{message.sender}: {message.message}"
        for message in session.messages.order_by('created_at')
    ])

    messages = [
        {
            "role": "system",
            "content": (
                "You are a software requirements analyst inside BuildPilot. "
                "Create a plain-English requirements document using only "
                "the information provided. Do not invent confirmed facts. "
                "Put missing information in open_questions. "
                "Return valid JSON only, without Markdown formatting, "
                "using exactly these six keys: "
                "problem_statement, users, must_do, must_not_do, "
                "success_criteria, open_questions. "
                "Every value must be a string."
            )
        },
        {
            "role": "user",
            "content": (
                f"Client: {problem.client.name}\n"
                f"Original problem: {problem.description}\n\n"
                f"Brainstorming conversation:\n{conversation}\n\n"
                "Generate the requirements document."
            )
        }
    ]

    ai_response = get_ai_response(messages, json_output=True).strip()

    # Remove Markdown code fences if the AI adds them
    if ai_response.startswith("```"):
        ai_response = ai_response.split("\n", 1)[1]
        ai_response = ai_response.rsplit("```", 1)[0].strip()

    data = json.loads(ai_response)
    if not isinstance(data, dict):
        raise ValueError("AI returned invalid requirements.")

    required_fields = [
        'problem_statement',
        'users',
        'must_do',
        'must_not_do',
        'success_criteria',
        'open_questions'
    ]

    for field in required_fields:
        if field not in data or not isinstance(data[field], str):
            raise ValueError(f"Invalid AI requirements field: {field}")

    return {field: data[field] for field in required_fields}


@login_required
def requirements(request, problem_id):
    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return redirect('signup')

    workspace = membership.workspace

    problem = Problem.objects.annotate(**PROJECT_PAGE_FLAGS).filter(
        id=problem_id,
        workspace=workspace
    ).select_related('client').first()

    if not problem:
        return redirect('problems')

    document = RequirementDocument.objects.filter(
        problem=problem,
        workspace=workspace
    ).first()

    if request.method == 'POST':

        action = request.POST.get('action')
        # Approve requirements document
        if action == 'approve' and document:
            if document.status == 'draft':
                document.status = 'approved'
                document.approved_at = timezone.now()
                document.save()

            return redirect(
                'requirements',
                problem_id=problem.id
            )

        # Generate the first requirements document using AI
        if action == 'generate' and not document:
            try:
                with observe_run(problem, None, "requirements", "", MODEL_NAME), transaction.atomic():
                    Problem.objects.select_for_update().get(pk=problem.pk, workspace=workspace)
                    if RequirementDocument.objects.filter(problem=problem, workspace=workspace).exists():
                        return redirect("requirements", problem_id=problem.pk)
                    data = generate_requirements_content(problem)
                    document = RequirementDocument.objects.create(
                        workspace=workspace,
                        problem=problem
                    )

                    RequirementVersion.objects.create(
                        document=document,
                        workspace=workspace,
                        version_number=1,
                        **data
                    )

                return redirect(
                    'requirements',
                    problem_id=problem.id
                )

            except BrainstormingRequired:
                messages.warning(request, "Add a brainstorming message before generating requirements.")
            except (AIProviderError, RunLimitReached) as error:
                messages.error(request, str(error))
            except Exception:
                messages.error(request, "BuildPilot could not generate requirements. Please try again.")
            return redirect("requirements", problem_id=problem.pk)

        # Save edits as a new version
        if document and document.status == 'draft':
            form = RequirementForm(request.POST)

            if form.is_valid():
                latest_version = document.versions.order_by(
                    '-version_number'
                ).first()

                new_version = form.save(commit=False)
                new_version.document = document
                new_version.workspace = workspace
                new_version.version_number = (
                    latest_version.version_number + 1
                )

                new_version.save()

            return redirect(
                'requirements',
                problem_id=problem.id
            )

    latest_version = (
        document.versions.order_by('-version_number').first()
        if document else None
    )

    form = (
        RequirementForm(instance=latest_version)
        if latest_version else RequirementForm()
    )

    versions = document.versions.all() if document else []

    return render(request, 'core/requirements.html', {
        'problem': problem,
        'document': document,
        'form': form,
        'versions': versions
    })


@login_required
def technical_plan(request, problem_id):

    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return redirect('signup')

    workspace = membership.workspace

    problem = Problem.objects.annotate(**PROJECT_PAGE_FLAGS).filter(
        id=problem_id,
        workspace=workspace
    ).select_related('client').first()

    if not problem:
        return redirect('problems')

    document = RequirementDocument.objects.filter(
        problem=problem,
        workspace=workspace,
        status='approved'
    ).first()

    if not document:
        return redirect(
            'requirements',
            problem_id=problem.id
        )

    latest_version = document.versions.order_by(
        '-version_number'
    ).first()

    if not latest_version:
        return redirect(
            'requirements',
            problem_id=problem.id
        )

    plan = TechnicalPlan.objects.filter(
        problem=problem,
        workspace=workspace
    ).first()

    if request.method == 'POST':

        action = request.POST.get('action')

        # Approve technical plan and create tasks
        if action == 'approve' and plan:

            if plan.status == 'draft':

                try:
                    with observe_run(problem, None, "task_generation", "", MODEL_NAME), transaction.atomic():
                        locked_plan = TechnicalPlan.objects.select_for_update().get(
                            pk=plan.pk, workspace=workspace, problem=problem,
                        )
                        if locked_plan.status != "draft" or locked_plan.content != plan.content:
                            messages.warning(request, "The technical plan changed. Review it before approving.")
                            return redirect("technical_plan", problem_id=problem.pk)
                        generated_tasks = generate_tasks_from_plan(locked_plan.content)
                        for index, task_data in enumerate(
                            generated_tasks,
                            start=1
                        ):
                            Task.objects.create(
                                workspace=workspace,
                                technical_plan=locked_plan,
                                title=task_data['title'],
                                description=task_data['description'],
                                status='backlog',
                                task_order=index
                            )

                        locked_plan.status = 'approved'
                        locked_plan.approved_at = timezone.now()
                        locked_plan.save(update_fields=['status', 'approved_at'])

                    return redirect(
                        'technical_plan',
                        problem_id=problem.id
                    )

                except (AIProviderError, RunLimitReached) as error:
                    messages.error(request, str(error))
                except Exception:
                    messages.error(request, "BuildPilot could not generate tasks. Your plan is saved. Please try again.")
                return redirect("technical_plan", problem_id=problem.pk)

            else:
                return redirect(
                    'technical_plan',
                    problem_id=problem.id
                )

        # Generate technical plan using AI
        elif action == 'generate' and not plan:

            try:
                with observe_run(problem, None, "technical_plan", "", MODEL_NAME), transaction.atomic():
                    Problem.objects.select_for_update().get(pk=problem.pk, workspace=workspace)
                    if TechnicalPlan.objects.filter(problem=problem, workspace=workspace).exists():
                        return redirect("technical_plan", problem_id=problem.pk)
                    TechnicalPlan.objects.create(
                        workspace=workspace,
                        problem=problem,
                        content=generate_technical_plan(latest_version),
                    )

                return redirect(
                    'technical_plan',
                    problem_id=problem.id
                )

            except (AIProviderError, RunLimitReached) as error:
                messages.error(request, str(error))
            except Exception:
                messages.error(request, "BuildPilot could not generate the technical plan. Please try again.")
            return redirect("technical_plan", problem_id=problem.pk)

        # Save technical plan edits
        elif plan and plan.status == 'draft':

            form = TechnicalPlanForm(request.POST)

            if form.is_valid():

                if not TechnicalPlan.objects.filter(
                    pk=plan.pk, workspace=workspace, problem=problem, status="draft",
                ).update(content=form.cleaned_data["content"]):
                    messages.warning(request, "The technical plan has already been approved.")

                return redirect(
                    'technical_plan',
                    problem_id=problem.id
                )

    # Prepare the technical plan form
    form = (
        TechnicalPlanForm(instance=plan)
        if plan else TechnicalPlanForm()
    )

    # Convert Markdown into formatted HTML
    plan_html = ""

    if plan:

        rendered_content = markdown.markdown(
            plan.content,
            extensions=[
                'tables',
                'fenced_code'
            ]
        )

        allowed_tags = bleach.sanitizer.ALLOWED_TAGS.union({
            'h1', 'h2', 'h3', 'h4',
            'p', 'br', 'hr',
            'ul', 'ol', 'li',
            'pre', 'code',
            'table', 'thead', 'tbody',
            'tr', 'th', 'td',
            'blockquote',
            'strong', 'em'
        })

        plan_html = bleach.clean(
            rendered_content,
            tags=allowed_tags,
            attributes={
                'a': ['href', 'title'],
                'code': ['class'],
                'pre': ['class']
            },
            protocols=[
                'http',
                'https',
                'mailto'
            ],
            strip=True
        )

    return render(
        request,
        'core/technical_plan.html',
        {
            'problem': problem,
            'plan': plan,
            'form': form,
            'plan_html': plan_html,
        }
    )




@login_required
def task_board(request, problem_id):

    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return redirect('signup')

    workspace = membership.workspace

    problem = Problem.objects.annotate(**PROJECT_PAGE_FLAGS).filter(
        id=problem_id,
        workspace=workspace
    ).select_related('client').first()

    if not problem:
        return redirect('problems')

    plan = TechnicalPlan.objects.filter(
        problem=problem,
        workspace=workspace,
        status='approved'
    ).first()

    if not plan:
        return redirect(
            'technical_plan',
            problem_id=problem.id
        )

    if request.method == 'POST':

        task_id = request.POST.get('task_id')
        action = request.POST.get('action')

        task = Task.objects.filter(
            id=task_id,
            workspace=workspace,
            technical_plan=plan
        ).first()

        if not task:
            messages.error(
                request,
                'Task not found.'
            )

            return redirect(
                'task_board',
                problem_id=problem.id
            )

        reviewable_task = Task.objects.filter(
            pk=task.pk, workspace=workspace, technical_plan=plan, status="needs_human_check",
        )

        # Human approves AI-generated work.
        if action == 'approve':

            if reviewable_task.update(status="done", reviewed_at=timezone.now()):
                messages.success(request, 'Task approved successfully!')
            else:
                messages.error(request, 'Only tasks awaiting human review can be approved.')

        # Human sends AI-generated work back.
        elif action == 'send_back':

            if task.status != 'needs_human_check':

                messages.error(
                    request,
                    'Only tasks awaiting human review can be sent back.'
                )

            else:

                review_comment = request.POST.get(
                    'review_comment',
                    ''
                ).strip()

                if not review_comment:

                    messages.error(
                        request,
                        'Please provide a comment before sending the task back.'
                    )

                else:

                    updated = reviewable_task.update(
                        status="sent_back", review_comment=review_comment,
                        reviewed_at=timezone.now(), send_back_count=F("send_back_count") + 1,
                    )
                    if updated:
                        messages.success(request, 'Task sent back for rework. Feedback saved successfully.')
                    else:
                        messages.error(request, 'Only tasks awaiting human review can be sent back.')

        # Allow ordinary status movement, but never direct approval.
        elif action == 'update_status':

            new_status = request.POST.get('status')

            manual_moves = {'backlog': 'ready_ai', 'ready_ai': 'backlog'}
            if manual_moves.get(task.status) == new_status and Task.objects.filter(
                pk=task.pk, status=task.status,
            ).update(status=new_status):
                messages.success(
                    request,
                    'Task status updated successfully.'
                )

            else:

                messages.error(
                    request,
                    'Invalid task status.'
                )

        else:

            messages.error(
                request,
                'Invalid task action.'
            )

        return redirect(
            'task_board',
            problem_id=problem.id
        )

    latest_run = AIRun.objects.filter(
        workspace=workspace, problem=problem, task_id=OuterRef("pk"), status="succeeded",
    ).exclude(run_type="retry_demo").order_by("-id")
    tasks = Task.objects.filter(workspace=workspace, technical_plan=plan).annotate(
        run_summary=Subquery(latest_run.values("summary")[:1]),
        changed_files=Subquery(latest_run.values("changed_files")[:1]),
    ).order_by("task_order")

    return render(
        request,
        'core/task_board.html',
        {
            'problem': problem,
            'plan': plan,
            'tasks': tasks,
            'status_choices': Task.STATUS_CHOICES,
            'retry_demo_available': settings.BUILDPILOT_RETRY_DEMO and request.user.is_staff,
        }
    )


@login_required
@require_POST
def run_ai_task(request, problem_id, task_id):

    retry_mode = request.POST.get("retry_demo")
    retry_demo = "exhaustion" if retry_mode == "exhaustion" else retry_mode == "1"
    if retry_demo and not (settings.BUILDPILOT_RETRY_DEMO and request.user.is_staff):
        return HttpResponseForbidden("Controlled retry demonstration is unavailable.")

    # ==========================================
    # 1. GET USER WORKSPACE
    # ==========================================

    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        messages.error(
            request,
            "Workspace membership not found."
        )
        return redirect('problems')

    workspace = membership.workspace

    # ==========================================
    # 2. VALIDATE PROBLEM
    # ==========================================

    problem = Problem.objects.filter(
        id=problem_id,
        workspace=workspace
    ).first()

    if not problem:
        messages.error(request, "Problem not found.")
        return redirect('problems')

    # ==========================================
    # 3. VALIDATE APPROVED TECHNICAL PLAN
    # ==========================================

    plan = TechnicalPlan.objects.filter(
        problem=problem,
        workspace=workspace,
        status='approved'
    ).first()

    if not plan:
        messages.error(
            request,
            "An approved technical plan is required."
        )
        return redirect(
            'task_board',
            problem_id=problem.id
        )

    # ==========================================
    # 4. VALIDATE TASK
    # ==========================================

    task = Task.objects.filter(
        id=task_id,
        workspace=workspace,
        technical_plan=plan
    ).first()

    if not task:
        messages.error(request, "Task not found.")
        return redirect(
            'task_board',
            problem_id=problem.id
        )

    if retry_demo and task.status != "ready_ai":
        return HttpResponseForbidden("Only Ready for AI tasks can use the controlled retry demonstration.")

    try:
        executed = execute_task(
            problem, task,
            lambda level, message: getattr(messages, level)(request, message),
            retry_demo=retry_demo,
        )
        if retry_demo == "exhaustion" or (retry_demo and executed):
            return redirect("run_history", problem_id=problem.pk)
    except AIQuotaExceeded as error:
        messages.error(request, str(error))
    return redirect("task_board", problem_id=problem.pk)


# ==========================================
# BUG REPORTING SYSTEM
# ==========================================


# Get the current user's workspace
def get_bug_workspace(request):

    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related('workspace').first()

    if not membership:
        return None

    return membership.workspace


# Find a bug belonging to the current workspace
# and the specified project.
def get_workspace_bug(workspace, problem, bug_id):

    return get_object_or_404(
        BugReport.objects.select_related(
            'task',
            'task__technical_plan'
        ),
        id=bug_id,
        workspace=workspace,
        task__workspace=workspace,
        task__technical_plan__workspace=workspace,
        task__technical_plan__problem=problem
    )


@login_required
@require_http_methods(["GET"])
def review_changes(request, problem_id, item_id, kind):
    workspace = get_bug_workspace(request)
    if workspace is None:
        return HttpResponseForbidden("Workspace membership is required.")
    problem = get_object_or_404(
        Problem.objects.select_related("client").annotate(**PROJECT_PAGE_FLAGS), pk=problem_id,
        workspace=workspace, client__workspace=workspace,
    )
    allowed_bases = ("main",)
    if kind == "bug":
        item = get_workspace_bug(workspace, problem, item_id)
        back_url = reverse("bug_detail", args=[problem.pk, item.pk])
    else:
        item = get_object_or_404(
            Task, pk=item_id, workspace=workspace,
            technical_plan__workspace=workspace, technical_plan__problem=problem,
        )
        back_url = reverse("task_board", args=[problem.pk])

    context = {"problem": problem, "item": item, "back_url": back_url}
    latest_run = AIRun.objects.filter(
        workspace=workspace, problem=problem, pull_request_url=item.pull_request_url,
        **({"bug": item} if kind == "bug" else {"task": item}),
    ).first()
    if latest_run:
        context["review_email"] = latest_run.steps.filter(name="Reviewer email").first()
    if kind == "bug":
        allowed_bases = bug_review_bases(item, latest_run)
    try:
        context["changes"] = get_pull_request_changes(
            item.pull_request_url, item.ai_branch, allowed_bases=allowed_bases,
        )
        if kind == "bug":
            context["bug_ci"] = bug_ci_status(context["changes"])
    except PullRequestChangesError as error:
        context["error"] = str(error)
    return render(request, "core/review_changes.html", context)


# ==========================================
# CREATE BUG REPORT
# ==========================================

@login_required
def report_bug(request, problem_id, task_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect('signup')

    # Validate project ownership.
    problem = get_object_or_404(
        Problem.objects.annotate(**PROJECT_PAGE_FLAGS),
        id=problem_id,
        workspace=workspace
    )

    # Validate task ownership and project association.
    task = get_object_or_404(
        Task.objects.select_related('technical_plan'),
        id=task_id,
        workspace=workspace,
        technical_plan__workspace=workspace,
        technical_plan__problem=problem,
        technical_plan__status='approved'
    )

    if request.method == 'POST':

        form = BugReportForm(request.POST)

        if form.is_valid():

            bug = form.save(commit=False)

            # Assign protected fields on the server.
            bug.workspace = workspace
            bug.task = task
            bug.status = 'reported'

            bug.save()

            messages.success(
                request,
                "Bug reported successfully!"
            )

            return redirect(
                'bug_detail',
                problem_id=problem.id,
                bug_id=bug.id
            )

    else:

        form = BugReportForm()

    return render(
        request,
        'core/report_bug.html',
        {
            'workspace': workspace,
            'problem': problem,
            'task': task,
            'form': form,
        }
    )


# ==========================================
# DISPLAY PROJECT BUG REPORTS
# ==========================================

@login_required
def bug_reports(request, problem_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect('signup')

    problem = get_object_or_404(
        Problem.objects.annotate(**PROJECT_PAGE_FLAGS),
        id=problem_id,
        workspace=workspace
    )

    bugs = BugReport.objects.filter(
        workspace=workspace,
        task__workspace=workspace,
        task__technical_plan__workspace=workspace,
        task__technical_plan__problem=problem
    ).select_related(
        'task'
    ).order_by('-created_at')

    # Bug statistics
    total_bugs = bugs.count()

    reported_bugs = bugs.filter(
        status='reported'
    ).count()

    ready_bugs = bugs.filter(
        status='ready_ai'
    ).count()

    fixing_bugs = bugs.filter(
        status='ai_fixing'
    ).count()

    review_bugs = bugs.filter(
        status='needs_human_check'
    ).count()

    resolved_bugs = bugs.filter(
        status='resolved'
    ).count()

    sent_back_bugs = bugs.filter(
        status='sent_back'
    ).count()

    return render(
        request,
        'core/bug_reports.html',
        {
            'workspace': workspace,
            'problem': problem,
            'bugs': bugs,
            'total_bugs': total_bugs,
            'reported_bugs': reported_bugs,
            'ready_bugs': ready_bugs,
            'fixing_bugs': fixing_bugs,
            'review_bugs': review_bugs,
            'resolved_bugs': resolved_bugs,
            'sent_back_bugs': sent_back_bugs,
        }
    )


# ==========================================
# DISPLAY INDIVIDUAL BUG DETAILS
# ==========================================

@login_required
def bug_detail(request, problem_id, bug_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect('signup')

    problem = get_object_or_404(
        Problem.objects.annotate(**PROJECT_PAGE_FLAGS),
        id=problem_id,
        workspace=workspace
    )

    bug = get_workspace_bug(
        workspace,
        problem,
        bug_id
    )

    try:
        validate_ai_branch(bug.ai_branch)
        has_review_changes = pull_request_number(bug.pull_request_url) > 0
    except ValueError:
        has_review_changes = False

    test_check = AIRun.objects.filter(
        workspace=workspace, problem=problem, bug=bug,
        pull_request_url=bug.pull_request_url,
    ).order_by("-pk").first() if has_review_changes else None

    return render(
        request,
        'core/bug_detail.html',
        {
            'workspace': workspace,
            'problem': problem,
            'bug': bug,
            'task': bug.task,
            'has_review_changes': has_review_changes,
            'test_check': test_check.steps.filter(name="Regression test changes").first() if test_check else None,
        }
    )


# ==========================================
# UPDATE BUG STATUS
# ==========================================

@login_required
@require_POST
def update_bug_status(request, problem_id, bug_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect('signup')

    problem = get_object_or_404(
        Problem,
        id=problem_id,
        workspace=workspace
    )

    bug = get_workspace_bug(
        workspace,
        problem,
        bug_id
    )

    action = request.POST.get('action', '')

    # Consultant prepares a reported bug for AI fixing.
    if action == 'ready_ai':

        updated = BugReport.objects.filter(
            id=bug.id,
            workspace=workspace,
            status='reported'
        ).update(
            status='ready_ai'
        )

        if updated:

            messages.success(
                request,
                "Bug is now ready for AI fixing."
            )

        else:

            messages.error(
                request,
                "Only newly reported bugs can be "
                "marked Ready for AI."
            )

    # Consultant returns an unstarted bug to Reported.
    elif action == 'reported':

        updated = BugReport.objects.filter(
            id=bug.id,
            workspace=workspace,
            status='ready_ai'
        ).update(
            status='reported'
        )

        if updated:

            messages.success(
                request,
                "Bug moved back to Reported."
            )

        else:

            messages.error(
                request,
                "Only bugs waiting for AI can be "
                "moved back to Reported."
            )

    else:

        messages.error(
            request,
            "Invalid bug status action."
        )

    return redirect(
        'bug_detail',
        problem_id=problem.id,
        bug_id=bug.id
    )


@login_required
@require_POST
def run_ai_bug(request, problem_id, bug_id):

    # ==========================================
    # WORKSPACE VALIDATION
    # ==========================================

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect("signup")

    problem = get_object_or_404(
        Problem,
        id=problem_id,
        workspace=workspace
    )

    bug = get_workspace_bug(
        workspace,
        problem,
        bug_id
    )

    # ==========================================
    # STATUS VALIDATION
    # ==========================================

    if bug.status not in {
        "ready_ai",
        "sent_back"
    }:

        messages.error(
            request,
            "Only bugs marked Ready for AI or "
            "Sent Back can be processed."
        )

        return redirect(
            "bug_detail",
            problem_id=problem.id,
            bug_id=bug.id
        )

    previous_status = bug.status

    # ==========================================
    # VALIDATE RELATED TASK
    # ==========================================

    if bug.task.technical_plan.status != "approved":

        messages.error(
            request,
            "The related technical plan must be approved."
        )

        return redirect(
            "bug_detail",
            problem_id=problem.id,
            bug_id=bug.id
        )

    if not bug.task.ai_branch or not bug.task.pull_request_url:

        messages.error(
            request,
            "The related task must have a GitHub "
            "branch and pull request before AI can fix it."
        )

        return redirect(
            "bug_detail",
            problem_id=problem.id,
            bug_id=bug.id
        )

    # ==========================================
    # PREVENT DUPLICATE EXECUTION
    # ==========================================

    updated = claim_execution(problem, bug, previous_status)

    if not updated:

        messages.error(
            request,
            "This bug is already being processed "
            "or its status has changed."
        )

        return redirect(
            "bug_detail",
            problem_id=problem.id,
            bug_id=bug.id
        )

    bug.refresh_from_db()

    # ==========================================
    # CREATE UNIQUE BUG FIX BRANCH NAME
    # ==========================================

    timestamp = timezone.now().strftime(
        "%Y%m%d%H%M%S"
    )

    unique_suffix = uuid4().hex[:8]

    branch_name = (
        f"ai/bug-{bug.id}-"
        f"{timestamp}-{unique_suffix}"
    )

    try:

        with observe_run(problem, bug, "bug", branch_name, MODEL_NAME) as run:
            # ==========================================
            # DETERMINE AUTHORIZED BASE BRANCH
            # ==========================================

            base_branch = get_bug_base_branch(
                bug.task
            )
            run.limits["bug_base_branch"] = base_branch

            # ==========================================
            # LOAD PROJECT SKILL FILE
            # ==========================================

            project_lessons = select_run_lessons(
                problem,
                f"{bug.title} {bug.steps_to_reproduce} {bug.expected_behavior} "
                f"{bug.actual_behavior} {bug.review_comment} {bug.task.title} {bug.task.description}",
                task_id=bug.task_id, exclude_bug_id=bug.pk,
            )

            # ==========================================
            # EXECUTE AI Bug FIX
            # ==========================================

            result = run_ai_bug_fix (
                bug=bug,
                branch_name=branch_name,
                base_branch=base_branch,
                project_lessons=project_lessons,
                max_tool_calls=100
            )

            # ==========================================
            # VALIDATE EXECUTION RESULT
            # ==========================================

            if not result.get("success"):

                raise RuntimeError(
                    "AI bug fixing was not successful."
                )

            pull_request_url = result.get(
                "pull_request_url",
                ""
            )

            pull_request_number(pull_request_url)

            if result.get("branch_name") != branch_name:

                raise RuntimeError(
                    "AI returned an unexpected branch."
                )

            if result.get("base_branch") != base_branch:

                raise RuntimeError(
                    "AI returned an unexpected base branch."
                )

            test_check_started = monotonic()
            test_error = ""
            test_files = []
            try:
                changes = get_pull_request_changes(pull_request_url, branch_name, allowed_bases=(base_branch,))
                test_files = changed_regression_tests(changes["files"])
                if not test_files:
                    test_error = "No qualifying regression test was added or updated in the pull request."
            except PullRequestChangesError as error:
                test_error = f"Could not verify regression test changes. {error}"
            record_step(
                "system", "Regression test changes", test_check_started,
                outputs={"test_files": test_files}, error=test_error,
            )

            # ==========================================
            # PREPARE DIAGNOSIS AND CHANGED FILES
            # ==========================================

            diagnosis = result.get(
                "diagnosis",
                ""
            )

            changed_files = result.get(
                "changed_files",
                []
            )

            if changed_files:

                diagnosis += "\n\nFiles Changed:\n"

                diagnosis += "\n".join(
                    f"- {file_path}"
                    for file_path in changed_files
                )

            diagnosis += (
                f"\n\nBase Branch: {base_branch}"
            )

            diagnosis += (
                "\n\nTesting Status: "
                "Human verification required."
            )

            summary_warning = result.get(
                "summary_warning",
                ""
            )

            if summary_warning:

                diagnosis += (
                    f"\n\nWarning: {summary_warning}"
                )

            # ==========================================
            # SAVE AI RESULTS
            # ==========================================

            saved = BugReport.objects.filter(
                id=bug.id,
                workspace=workspace,
                status="ai_fixing"
            ).update(
                ai_diagnosis=diagnosis,
                ai_branch=branch_name,
                pull_request_url=pull_request_url,
                lesson=result.get("lesson", ""),
                status="needs_human_check",
                resolved_at=None
            )

            if not saved:

                raise RuntimeError(
                    "Bug status changed before results "
                    "could be saved."
                )

            messages.success(
                request,
                "AI proposed a bug fix and created a "
                "pull request. Human review is required."
            )

            if summary_warning:

                messages.warning(
                    request,
                    summary_warning
                )

            run.summary = "GitHub accepted a proposed bug fix. Human verification is required."
            run.changed_files = result.get("changed_files", [])
            run.pull_request_url = pull_request_url
            if test_error:
                run.summary = f"Needs human. {test_error}"
                run.status = "needs_human"
                messages.warning(request, run.summary)
            else:
                run.status = "succeeded"

        if run.status == "succeeded":
            notify_reviewer(run, problem, bug)

    except (Exception, KeyboardInterrupt) as error:

        # ==========================================
        # RESTORE PREVIOUS STATUS ON FAILURE
        # ==========================================

        BugReport.objects.filter(
            id=bug.id,
            workspace=workspace,
            status="ai_fixing"
        ).update(
            status=previous_status
        )

        if isinstance(error, KeyboardInterrupt):
            raise
        if isinstance(error, (AIProviderError, RunLimitReached)):
            messages.error(request, str(error))
        else:
            messages.error(
                request, "AI bug fixing could not be completed. Review the Run Log before retrying.",
            )

    return redirect(
        "bug_detail",
        problem_id=problem.id,
        bug_id=bug.id
    )

def get_bug_base_branch(task):
    """
    Determine the correct base branch for a bug fix.

    Completed tasks use the repository default branch.
    Unfinished tasks retain their original PR-based selection.
    """

    if not task.ai_branch or not task.pull_request_url:
        raise ValueError(
            "The related task does not have a GitHub "
            "branch and pull request."
        )

    if not GITHUB_OWNER or not GITHUB_REPO:
        raise ValueError(
            "GitHub repository configuration is missing."
        )

    validate_ai_branch(task.ai_branch)

    pr_number = pull_request_number(task.pull_request_url)
    if task.status == "done":
        default_branch = get_repository_info().get("default_branch")
        validate_git_branch(default_branch)
        return default_branch

    api_url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/pulls/{pr_number}"
    )

    response = requests.get(
        api_url,
        headers=get_github_headers(),
        timeout=30
    )

    if not response.ok:
        raise RuntimeError(
            "Unable to verify the original task pull request."
        )

    pr_data = response.json()

    head = pr_data.get("head") or {}
    base = pr_data.get("base") or {}

    head_repo = head.get("repo") or {}
    base_repo = base.get("repo") or {}

    expected_repo = (
        f"{GITHUB_OWNER}/{GITHUB_REPO}".lower()
    )

    if (
        head_repo.get("full_name", "").lower()
        != expected_repo
        or base_repo.get("full_name", "").lower()
        != expected_repo
    ):
        raise ValueError(
            "The pull request repository is not authorized."
        )

    if head.get("ref") != task.ai_branch:
        raise ValueError(
            "The pull request branch does not match "
            "the related task branch."
        )

    if base.get("ref") != "main":
        raise ValueError(
            "The original task pull request must target main."
        )

    # If the original task was merged, fix main's code
    # through a separate bug branch.

    if pr_data.get("merged") is True:
        return "main"

    # If the original task is still open, fix its code
    # through a separate branch based on that task.

    if pr_data.get("state") == "open":
        return task.ai_branch

    raise ValueError(
        "The original task pull request was closed "
        "without merging. Bug fixing cannot continue."
    )


def bug_review_bases(bug, proposal):
    if proposal and (base := proposal.limits.get("bug_base_branch")):
        return (base,)
    # Preserve review access for proposals created before the base was logged.
    return ("main", bug.task.ai_branch)


@login_required
@require_POST
def review_bug_fix(request, problem_id, bug_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect("signup")

    problem = get_object_or_404(
        Problem,
        id=problem_id,
        workspace=workspace
    )

    bug = get_workspace_bug(
        workspace,
        problem,
        bug_id
    )

    if bug.status != "needs_human_check":

        messages.error(
            request,
            "Only bugs waiting for human review "
            "can be approved or sent back."
        )

        return redirect(
            "bug_detail",
            problem_id=problem.id,
            bug_id=bug.id
        )

    action = request.POST.get(
        "action", ""
    ).strip()

    review_comment = request.POST.get(
        "review_comment", ""
    ).strip()

    # ==========================================
    # APPROVE BUG FIX
    # ==========================================

    if action == "approve":

        last_proposal = AIRun.objects.filter(
            workspace=workspace, problem=problem, bug=bug, pull_request_url=bug.pull_request_url,
        ).order_by("-pk").first()
        if last_proposal and last_proposal.steps.filter(name="Regression test changes", success=False).exists():
            messages.error(request, "Send the fix back for a verified regression test before approving.")
            return redirect("bug_detail", problem_id=problem.id, bug_id=bug.id)

        try:
            validate_ai_branch(bug.ai_branch)
            pull_request_number(bug.pull_request_url)
            evidence = get_pull_request_changes(
                bug.pull_request_url, bug.ai_branch, allowed_bases=bug_review_bases(bug, last_proposal),
            )
            if not changed_regression_tests(evidence["files"]):
                raise PullRequestChangesError("A regression test change is required before approval.")
            ci = bug_ci_status(evidence)
            if ci != "Passed":
                raise PullRequestChangesError(ci)
            if not evidence["merged"]:
                raise PullRequestChangesError("A human must merge the passing pull request in GitHub before resolving this bug.")
        except ValueError:
            messages.error(request, "A fix branch and pull request are required before approval.")
        except PullRequestChangesError as error:
            messages.error(request, str(error))

        else:

            try:

                with transaction.atomic():

                    updated = BugReport.objects.filter(
                        id=bug.id,
                        workspace=workspace,
                        status="needs_human_check",
                        ai_branch=bug.ai_branch,
                        pull_request_url=bug.pull_request_url,
                    ).update(
                        status="resolved",
                        review_comment=review_comment,
                        resolved_at=timezone.now()
                    )

                    if not updated:

                        messages.error(
                            request,
                            "The bug status has already changed."
                        )

                    else:

                        bug.refresh_from_db()

                        lesson_saved = save_bug_lesson(bug)
                        if last_proposal:
                            AIRunStep.objects.create(
                                run=last_proposal, actor="human", name="Bug fix approved", success=True,
                                outputs={"head_sha": evidence["head_sha"], "ci_passed": True,
                                         "merged": True, "lesson_saved": lesson_saved},
                            )

                        if lesson_saved:

                            messages.success(
                                request,
                                "Bug fix approved successfully. "
                                "The lesson has been saved to "
                                "the project skill document."
                            )

                        else:

                            messages.success(
                                request,
                                "Bug fix approved successfully. "
                                "No new lesson was added."
                            )

            except Exception as error:

                print(
                    f"Bug Approval Error | "
                    f"Bug #{bug.id} | "
                    f"{type(error).__name__}"
                )

                messages.error(
                    request,
                    "Bug approval could not be completed. "
                    "Please check the server terminal."
                )

    # ==========================================
    # SEND BUG FIX BACK TO AI
    # ==========================================

    elif action == "send_back":

        if not review_comment:

            messages.error(
                request,
                "Please provide feedback explaining "
                "what AI needs to improve."
            )

        else:

            updated = BugReport.objects.filter(
                id=bug.id,
                workspace=workspace,
                status="needs_human_check"
            ).update(
                status="sent_back",
                review_comment=review_comment,
                resolved_at=None
            )

            if updated:

                messages.success(
                    request,
                    "Bug fix sent back successfully. "
                    "AI can now review your feedback "
                    "and attempt another fix."
                )

            else:

                messages.error(
                    request,
                    "The bug status has already changed."
                )

    # ==========================================
    # INVALID ACTION
    # ==========================================

    else:

        messages.error(
            request,
            "Invalid bug review action."
        )

    return redirect(
        "bug_detail",
        problem_id=problem.id,
        bug_id=bug.id
    )

@login_required
def project_skill(request, problem_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect("signup")

    problem = get_object_or_404(
        Problem.objects.annotate(**PROJECT_PAGE_FLAGS),
        id=problem_id,
        workspace=workspace
    )

    skill = get_project_skill(
        workspace=workspace,
        problem=problem
    )

    if request.method == "POST":

        content = request.POST.get("content", "").strip()

        if not content:

            messages.error(
                request,
                "The skill document cannot be empty."
            )

        elif len(content) > 50000:

            messages.error(
                request,
                "The skill document is too large."
            )

        else:

            with transaction.atomic():

                skill = ProjectSkill.objects.select_for_update().get(
                    id=skill.id,
                    workspace=workspace,
                    problem=problem
                )

                submitted_version = request.POST.get(
                    "version", ""
                )

                if submitted_version != skill.updated_at.isoformat():

                    messages.error(
                        request,
                        "The skill document has changed. "
                        "Review the latest content before editing again."
                    )

                else:

                    skill.content = content

                    skill.save(
                        update_fields=[
                            "content",
                            "updated_at"
                        ]
                    )

                    messages.success(
                        request,
                        "Project skill file updated successfully."
                    )

        return redirect(
            "project_skill",
            problem_id=problem.id
        )

    blocks = lesson_blocks(skill.content)
    project_uses = Q(lesson_uses__run__workspace=workspace, lesson_uses__run__problem=problem)
    lessons = approved_project_lessons(workspace.pk, problem.pk).filter(pk__in=blocks).annotate(
        usage_count=Count("lesson_uses", filter=project_uses),
        last_used=Max("lesson_uses__delivered_at", filter=project_uses),
    )
    return render(
        request,
        "core/project_skill.html",
        {
            "workspace": workspace,
            "problem": problem,
            "skill": skill,
            "skill_version": skill.updated_at.isoformat(),
            "tracked_lessons": [{"bug": bug, "text": blocks[bug.pk]} for bug in lessons],
        }
    )


@login_required
def download_project_skill(request, problem_id):

    workspace = get_bug_workspace(request)

    if not workspace:
        return redirect("signup")

    problem = get_object_or_404(
        Problem,
        id=problem_id,
        workspace=workspace
    )

    skill = get_project_skill(
        workspace=workspace,
        problem=problem
    )

    response = HttpResponse(
        skill.content,
        content_type="text/markdown; charset=utf-8"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="project-{problem.id}-SKILL.md"'
    )

    return response
@login_required
@require_POST
def run_next_ai_task(request, problem_id):

    membership = WorkspaceMember.objects.filter(
        user=request.user
    ).select_related("workspace").first()

    if not membership:
        messages.error(
            request,
            "Workspace membership not found."
        )
        return redirect("problems")

    workspace = membership.workspace

    problem = Problem.objects.filter(
        id=problem_id,
        workspace=workspace
    ).first()

    if not problem:
        messages.error(
            request,
            "Problem not found."
        )
        return redirect("problems")

    plan = TechnicalPlan.objects.filter(
        problem=problem,
        workspace=workspace,
        status="approved"
    ).first()

    if not plan:
        messages.error(
            request,
            "An approved technical plan is required."
        )
        return redirect(
            "task_board",
            problem_id=problem.id
        )

    next_task = ready_tasks().filter(technical_plan=plan).first()

    if not next_task:

        messages.info(
            request,
            "No tasks are currently Ready for AI."
        )

        return redirect(
            "task_board",
            problem_id=problem.id
        )

    # Reuse the existing AI execution function.

    return run_ai_task(
        request,
        problem_id=problem.id,
        task_id=next_task.id
    )

def project_runs(user, problem_id):
    problem = get_object_or_404(
        Problem.objects.select_related("client").annotate(**PROJECT_PAGE_FLAGS), pk=problem_id,
        client__workspace_id=F("workspace_id"), workspace__in=WorkspaceMember.objects.filter(
            user=user,
        ).values("workspace_id"),
    )
    runs = AIRun.objects.filter(workspace_id=problem.workspace_id, problem=problem).filter(
        Q(task__isnull=True) | Q(
            task__workspace_id=problem.workspace_id,
            task__technical_plan__workspace_id=problem.workspace_id,
            task__technical_plan__problem=problem,
        ),
        Q(bug__isnull=True) | Q(
            bug__workspace_id=problem.workspace_id,
            bug__task__workspace_id=problem.workspace_id,
            bug__task__technical_plan__workspace_id=problem.workspace_id,
            bug__task__technical_plan__problem=problem,
        ),
    )
    return problem, runs


@login_required
@require_http_methods(["GET"])
def project_report(request, problem_id):
    problem, runs = project_runs(request.user, problem_id)
    workspace_id = problem.workspace_id
    tasks = Task.objects.filter(
        workspace_id=workspace_id, technical_plan__workspace_id=workspace_id,
        technical_plan__problem=problem,
    )
    task_counts = tasks.aggregate(
        total=Count("pk"),
        completed=Count("pk", filter=Q(status="done")),
        sent_back=Count("pk", filter=(
            Q(send_back_count__gt=0) | Q(status="sent_back") | ~Q(review_comment="")
        )),
        recorded_events=Sum("send_back_count", default=0),
    )
    bugs = BugReport.objects.filter(workspace_id=workspace_id, task__in=tasks)
    bug_counts = bugs.aggregate(reported=Count("pk"), fixed=Count("pk", filter=Q(status="resolved")))
    timings = runs.filter(
        task__in=tasks.filter(status="done"), bug__isnull=True, run_type__in=("build", "rework"),
        finished_at__isnull=False, duration_ms__gt=0,
    ).order_by().values("task_id").annotate(task_duration=Sum("duration_ms")).aggregate(
        average_ms=Avg("task_duration"), timed_tasks=Count("task_duration"),
    )
    average_ms = timings["average_ms"]
    return render(request, "core/project_report.html", {
        "problem": problem, "tasks": task_counts, "bugs": bug_counts,
        "average_seconds": average_ms / 1000 if average_ms is not None else None,
        "timed_tasks": timings["timed_tasks"],
        "completion_percent": 100 * task_counts["completed"] / task_counts["total"] if task_counts["total"] else 0,
    })


@login_required
def run_history(request, problem_id):
    problem, runs = project_runs(request.user, problem_id)
    return render(request, "core/run_log.html", {
        "problem": problem, "runs": runs.select_related("task", "bug")[:100],
    })


@login_required
def run_detail(request, problem_id, run_id):
    problem, runs = project_runs(request.user, problem_id)
    run = get_object_or_404(runs.prefetch_related("steps"), pk=run_id)
    usage = run.usage
    if not run.limits:
        # Some pre-settings runs already recorded Gemini usage in their steps.
        usage = {}
        for step in run.steps.all():
            if step.actor == "ai":
                usage["requests"] = usage.get("requests", 0) + 1
                tokens = step.outputs.get("usage", {})
                for field in TOKEN_FIELDS:
                    count = tokens.get(field)
                    if type(count) is int and count >= 0:
                        usage[field] = usage.get(field, 0) + count
    tracked_lessons = list(run.lesson_uses.filter(
        origin_bug__in=approved_project_lessons(problem.workspace_id, problem.pk),
    ).select_related("origin_bug").order_by("origin_bug_id"))
    requests_by_sequence = []
    for step in run.steps.all():
        attempt = step.outputs.get("attempt")
        if step.actor != "ai" or step.name != "Gemini completion" or not attempt:
            continue
        if attempt == 1 or not requests_by_sequence:
            requests_by_sequence.append({
                "sequence": step.outputs.get("request_sequence", len(requests_by_sequence) + 1),
                "attempts": [],
            })
        started = step.outputs.get("attempt_started_at")
        finished = step.outputs.get("attempt_finished_at")
        requests_by_sequence[-1]["attempts"].append({
            "step": step,
            "started": parse_datetime(started) if started else None,
            "finished": parse_datetime(finished) if finished else None,
        })
    retry_requests = [
        entry for entry in requests_by_sequence
        if any(row["step"].outputs["attempt"] > 1 or row["step"].outputs.get("retry_delay_seconds")
               or row["step"].outputs.get("simulated_failure")
               for row in entry["attempts"])
    ]
    retry_attempts = [row["step"].outputs for entry in retry_requests for row in entry["attempts"]]
    waits = [
        row["step"].outputs.get("retry_wait_seconds")
        for entry in retry_requests
        for index, row in enumerate(entry["attempts"])
        if row["step"].outputs.get("retry_delay_seconds") or index < len(entry["attempts"]) - 1
    ]
    lesson_selection = next((step for step in run.steps.all() if step.name == "Project lesson selection"), None)
    selected_at = lesson_selection.outputs.get("selected_at") if lesson_selection else None
    return render(request, "core/run_log.html", {
        "problem": problem, "run": run,
        "retry_requests": retry_requests,
        "max_provider_retries": MAX_PROVIDER_RETRIES,
        "retry_count": sum(outputs["attempt"] > 1 for outputs in retry_attempts),
        "retry_wait_total": sum(waits) if waits and None not in waits else None,
        "controlled_retry_demo": any(outputs.get("simulated_failure") for outputs in retry_attempts),
        "lesson_context_delivered": bool(tracked_lessons) or any(
            step.actor == "ai" and step.outputs.get("skill_context_delivered") is True
            for step in run.steps.all()
        ),
        "tracked_lessons": tracked_lessons,
        "lesson_selection": lesson_selection,
        "lesson_selected_at": parse_datetime(selected_at) if selected_at else None,
        "delivered_lesson_ids": {use.origin_bug_id for use in tracked_lessons},
        "metrics": {field: usage.get(field) for field in (*TOKEN_FIELDS, "requests")},
        "estimated_cost": None if usage.get("unpriced_response") else usage.get("estimated_cost"),
    })
