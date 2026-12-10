import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone as utc_timezone
from decimal import Decimal, InvalidOperation
from time import monotonic

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import AIRun, AIRunStep, LessonUse, Problem, WorkspaceAISettings
from .skill_service import DEFAULT_SKILL_CONTENT, approved_project_lessons, get_project_skill, lesson_blocks


active_run = ContextVar("active_ai_run", default=None)
RUN_DEADLINE_SECONDS = 230
TOKEN_FIELDS = ("prompt_tokens", "completion_tokens", "total_tokens")


class RunValidationError(RuntimeError):
    """An execution validation failure with a safe message for the Run Log."""


class RunLimitReached(RunValidationError):
    """Stop the current run and leave its item available for review or retry."""


class RetryExhausted(RunValidationError):
    """The controlled retry demonstration reached its configured limit."""


@dataclass
class RunContext:
    run: AIRun
    deadline: float
    pending_steps: list | None
    lesson_content: str = ""
    retry_demo: bool | str = False
    request_sequence: int = 0
    daily_cost_limit: Decimal | None = None
    daily_opening_costs: dict | None = None
    pending_lesson_uses: list | None = None


def model_pricing():
    rates = {}
    for kind in ("INPUT", "OUTPUT"):
        try:
            rate = Decimal(str(getattr(settings, f"GEMINI_{kind}_USD_PER_MILLION")))
        except (InvalidOperation, ValueError):
            return {}
        if not rate.is_finite() or not 0 <= rate <= 1_000_000:
            return {}
        rates[kind.lower()] = str(rate)
    return rates


@contextmanager
def observe_run(problem, item, run_type, branch, model, *, retry_demo=False):
    # Project row locking serializes the budget check and the recording of any
    # actual usage. The nested planning transactions may roll back independently.
    failure = None
    with transaction.atomic():
        locked = Problem.objects.select_for_update().get(pk=problem.pk, workspace_id=problem.workspace_id)
        try:
            with _observe_run(locked, item, run_type, branch, model, retry_demo=retry_demo) as run:
                yield run
        except BaseException as error:
            failure = error
    if failure is not None:
        raise failure


def daily_usage(problem, day, *, exclude_run=None):
    start = datetime.combine(day, time.min, tzinfo=utc_timezone.utc)
    total = Decimal("0")
    unpriced = 0
    runs = AIRun.objects.filter(
        workspace_id=problem.workspace_id, problem_id=problem.pk,
        started_at__gte=start - timedelta(seconds=RUN_DEADLINE_SECONDS),
        started_at__lt=start + timedelta(days=1),
    ).exclude(pk=exclude_run).values_list("started_at", "usage")
    for started_at, usage in runs:
        run_day = started_at.astimezone(utc_timezone.utc).date()
        daily_costs = usage.get("cost_by_utc_day")
        if daily_costs is not None:
            total += Decimal(daily_costs.get(day.isoformat(), "0"))
        elif run_day == day and "estimated_cost" in usage:
            total += Decimal(usage["estimated_cost"])
        if run_day == day and (usage.get("unpriced_response") or not daily_costs and "estimated_cost" not in usage):
            if usage.get("requests") or not usage:
                unpriced += 1
    return total, unpriced


def utc_day():
    return timezone.now().astimezone(utc_timezone.utc).date()


@contextmanager
def _observe_run(problem, item, run_type, branch, model, *, retry_demo=False):
    limits = WorkspaceAISettings.objects.filter(workspace_id=problem.workspace_id).first()
    if limits is None:
        limits = WorkspaceAISettings()
    run = AIRun.objects.create(
        workspace_id=problem.workspace_id, problem=problem, branch=branch,
        model=model, run_type=run_type,
        limits={
            "max_total_tokens": limits.max_total_tokens,
            "max_estimated_cost": str(limits.max_estimated_cost) if limits.max_estimated_cost is not None else None,
            "max_tool_calls": limits.max_tool_calls,
            "daily_cost_limit": str(problem.daily_cost_limit) if problem.daily_cost_limit is not None else None,
            "pricing": model_pricing(),
        },
        usage={"requests": 0},
        **({"bug": item} if run_type == "bug" else {"task": item}),
    )
    started = monotonic()
    # Planning writes run inside an atomic transaction. Keep its steps through rollback.
    context = RunContext(
        run, started + RUN_DEADLINE_SECONDS, [] if item is None else None, retry_demo=retry_demo,
        daily_cost_limit=problem.daily_cost_limit, daily_opening_costs={},
        pending_lesson_uses=[] if item is None else None,
    )
    token = active_run.set(context)
    try:
        check_daily_limit(context)
        yield run
        if run.status == "running":
            run.status = "succeeded"
    except BaseException as error:
        run.status = "failed"
        if isinstance(error, (RunLimitReached, RetryExhausted)):
            run.limit_reason = str(error)
        run.summary = str(error) if (
            isinstance(error, RunValidationError) or type(error).__name__ == "AIQuotaExceeded"
        ) else (
            f"Execution stopped ({type(error).__name__}). See the recorded steps."
        )
        raise
    finally:
        active_run.reset(token)
        if context.pending_steps:
            AIRunStep.objects.bulk_create(context.pending_steps)
        if context.pending_lesson_uses:
            LessonUse.objects.bulk_create(context.pending_lesson_uses, ignore_conflicts=True)
        run.finished_at = timezone.now()
        run.duration_ms = int((monotonic() - started) * 1000)
        run.tool_call_count = run.steps.filter(actor="native").count()
        run.save()


def check_daily_limit(context):
    if context.daily_cost_limit is None:
        return None
    run = context.run
    if not run.limits["pricing"] or run.usage.get("unpriced_response"):
        raise RunLimitReached("Daily project cost limit requires Gemini pricing and reported usage.")
    day = utc_day()
    key = day.isoformat()
    if key not in context.daily_opening_costs:
        context.daily_opening_costs[key], _ = daily_usage(run.problem, day, exclude_run=run.pk)
    spent = context.daily_opening_costs[key] + Decimal(run.usage.get("cost_by_utc_day", {}).get(key, "0"))
    if spent >= context.daily_cost_limit:
        raise RunLimitReached("Daily project cost limit reached. New AI runs can resume at 00:00 UTC.")
    return context.daily_cost_limit - spent

def stage_project_lessons(content):
    context = active_run.get()
    if context and content.strip() and content.strip() != DEFAULT_SKILL_CONTENT.strip():
        context.lesson_content = content


def select_run_lessons(problem, task_context, *, task_id=None, exclude_bug_id=None):
    skill = get_project_skill(problem.workspace, problem)
    blocks = lesson_blocks(skill.content)
    words = set(re.findall(r"[a-z0-9_]{4,}", task_context.casefold()))
    words -= {"about", "after", "before", "from", "lesson", "project", "task", "that", "this", "when", "with"}
    ranked = []
    for bug in approved_project_lessons(problem.workspace_id, problem.pk).filter(pk__in=blocks).exclude(
        pk=exclude_bug_id,
    ):
        related = set(re.findall(r"[a-z0-9_]{4,}", f"{bug.title} {blocks[bug.pk]}".casefold()))
        matches = sorted(words & related)
        same_task = bug.task_id == task_id
        if matches or same_task:
            reason = "Shared terms: " + ", ".join(matches) if matches else "Approved lesson from this task."
            ranked.append((bug, len(matches), reason))
    ranked.sort(key=lambda entry: (-entry[1], entry[0].pk))
    rows = [
        {"rank": rank, "bug_id": bug.pk, "title": redact_metadata(bug.title),
         "lesson": redact_metadata(blocks[bug.pk]),
         "reason": redact_metadata(reason)}
        for rank, (bug, _, reason) in enumerate(ranked[:3], start=1)
    ]
    record_step("system", "Project lesson selection", monotonic(), outputs={
        "lessons": rows, "selected_at": timezone.now().isoformat(),
    })
    content = "\n\n".join(
        f"<!-- bug-lesson-{row['bug_id']} -->\n### {row['title']}\n"
        f"**Lesson Learned:**\n\n{row['lesson']}\n\n---"
        for row in rows
    )
    stage_project_lessons(content)
    return content


def record_lesson_delivery(messages):
    context = active_run.get()
    if not context or not context.lesson_content or context.run.used_lessons:
        return None
    if not any(
        message.get("role") in ("system", "user")
        and isinstance(message.get("content"), str)
        and context.lesson_content in message["content"]
        for message in messages
    ):
        return None

    run = context.run
    bugs = approved_project_lessons(run.workspace_id, run.problem_id).filter(
        Q(resolved_at__isnull=True) | Q(resolved_at__lte=run.started_at),
        pk__in=lesson_blocks(context.lesson_content),
    ).exclude(pk=run.bug_id).values_list("pk", flat=True)
    uses = [LessonUse(run=run, origin_bug_id=bug_id) for bug_id in bugs]
    if context.pending_lesson_uses is None:
        LessonUse.objects.bulk_create(uses, ignore_conflicts=True)
    else:
        context.pending_lesson_uses.extend(uses)
    run.used_lessons = True
    return len(uses)


def time_remaining():
    context = active_run.get()
    return context.deadline - monotonic() if context else RUN_DEADLINE_SECONDS


def remaining_requests(max_requests):
    context = active_run.get()
    return max_requests - context.run.usage["requests"] if context else max_requests


def check_run_limits():
    context = active_run.get()
    if not context:
        return 8192
    run = context.run
    daily_remaining = check_daily_limit(context)
    if time_remaining() <= 1:
        raise RunLimitReached("AI run time budget reached.")
    remaining = run.limits["max_total_tokens"] - run.usage.get("total_tokens", 0)
    if remaining <= 0:
        raise RunLimitReached("Total token limit reached.")
    cost_limit = run.limits["max_estimated_cost"]
    if cost_limit is not None or daily_remaining is not None:
        if not run.limits["pricing"] or run.usage.get("unpriced_response"):
            raise RunLimitReached("Estimated cost limit requires configured pricing and reported usage.")
        remaining_cost = (
            Decimal(cost_limit) - Decimal(run.usage.get("estimated_cost", "0"))
            if cost_limit is not None else daily_remaining
        )
        if remaining_cost <= 0:
            raise RunLimitReached("Estimated cost limit reached.")
        if daily_remaining is not None:
            remaining_cost = min(remaining_cost, daily_remaining)
        output_rate = Decimal(run.limits["pricing"]["output"])
        if output_rate:
            remaining = min(remaining, int(remaining_cost * 1_000_000 / output_rate))
            if remaining < 1:
                raise RunLimitReached("Estimated cost budget is too small for another output token.")
    return min(remaining, 8192)


def check_tool_budget(completed, requested, hard_limit):
    context = active_run.get()
    limit = min(hard_limit, context.run.limits["max_tool_calls"]) if context else hard_limit
    if completed + requested > limit:
        raise RunLimitReached("AI reached the maximum tool-call limit. Execution was not confirmed.")


def record_provider_usage(tokens, *, response_ok):
    context = active_run.get()
    if not context:
        return
    run = context.run
    usage = run.usage
    usage["requests"] += 1
    for field, count in tokens.items():
        usage[field] = usage.get(field, 0) + count

    if any(field not in tokens for field in TOKEN_FIELDS):
        if response_ok or tokens:
            usage["unpriced_response"] = True
        return

    rates = run.limits["pricing"]
    if rates:
        input_tokens = tokens["prompt_tokens"]
        output_tokens = max(tokens["completion_tokens"], tokens["total_tokens"] - input_tokens)
        charge = (input_tokens * Decimal(rates["input"]) + output_tokens * Decimal(rates["output"])) / 1_000_000
        usage["estimated_cost"] = format(Decimal(usage.get("estimated_cost", "0")) + charge, "f")
        day = utc_day().isoformat()
        daily_costs = usage.setdefault("cost_by_utc_day", {})
        daily_costs[day] = format(Decimal(daily_costs.get(day, "0")) + charge, "f")


def record_artifacts(paths, pull_request_url=""):
    context = active_run.get()
    if context:
        run = context.run
        run.changed_files = list(dict.fromkeys([*run.changed_files, *paths]))
        if pull_request_url:
            run.pull_request_url = pull_request_url


def redact_metadata(value):
    for key in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "GITHUB_TOKEN", "DB_PASSWORD", "DJANGO_SECRET_KEY", "EMAIL_HOST_PASSWORD"):
        secret = os.getenv(key)
        if secret:
            value = value.replace(secret, "[redacted]")
    return re.sub(r"(?:gh[pousr]_|github_pat_|sk-or-v1-)[A-Za-z0-9_-]+", "[redacted]", value)


def record_step(actor, name, started, *, inputs=None, outputs=None, error="", finished=None):
    context = active_run.get()
    if context:
        finished = monotonic() if finished is None else finished
        step = AIRunStep(
            run=context.run, actor=actor, name=name,
            inputs={key: redact_metadata(value)[:255] for key, value in (inputs or {}).items()},
            outputs=outputs or {}, success=not error,
            error=error[:120], duration_ms=int((finished - started) * 1000),
        )
        if context.pending_steps is None:
            step.save()
        else:
            context.pending_steps.append(step)


def changed_paths(tool_results):
    return list(dict.fromkeys(
        redact_metadata(result["result"]["content"]["path"])
        for result in tool_results
        if result.get("success") and result.get("tool") == "commit_and_push"
        and isinstance(result.get("result", {}).get("content"), dict)
        and isinstance(result["result"]["content"].get("path"), str)
        and result["result"]["content"]["path"]
    ))
