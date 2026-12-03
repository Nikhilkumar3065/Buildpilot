import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from time import monotonic

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .models import AIRun, AIRunStep, LessonUse, WorkspaceAISettings
from .skill_service import DEFAULT_SKILL_CONTENT, approved_project_lessons, lesson_blocks


active_run = ContextVar("active_ai_run", default=None)
RUN_DEADLINE_SECONDS = 230
TOKEN_FIELDS = ("prompt_tokens", "completion_tokens", "total_tokens")


class RunValidationError(RuntimeError):
    """An execution validation failure with a safe message for the Run Log."""


class RunLimitReached(RunValidationError):
    """Stop the current run and leave its item available for review or retry."""


@dataclass
class RunContext:
    run: AIRun
    deadline: float
    pending_steps: list | None
    lesson_content: str = ""
    retry_demo: bool = False
    request_sequence: int = 0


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
            "pricing": model_pricing(),
        },
        usage={"requests": 0},
        **({"bug": item} if run_type == "bug" else {"task": item}),
    )
    started = monotonic()
    # Planning writes run inside an atomic transaction. Keep its steps through rollback.
    context = RunContext(run, started + RUN_DEADLINE_SECONDS, [] if item is None else None, retry_demo=retry_demo)
    token = active_run.set(context)
    try:
        yield run
        if run.status == "running":
            run.status = "succeeded"
    except BaseException as error:
        run.status = "failed"
        if isinstance(error, RunLimitReached):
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
        run.finished_at = timezone.now()
        run.duration_ms = int((monotonic() - started) * 1000)
        run.tool_call_count = run.steps.filter(actor="native").count()
        run.save()


def stage_project_lessons(content):
    context = active_run.get()
    if context and content.strip() and content.strip() != DEFAULT_SKILL_CONTENT.strip():
        context.lesson_content = content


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
    LessonUse.objects.bulk_create(uses, ignore_conflicts=True)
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
    if time_remaining() <= 1:
        raise RunLimitReached("AI run time budget reached.")
    remaining = run.limits["max_total_tokens"] - run.usage.get("total_tokens", 0)
    if remaining <= 0:
        raise RunLimitReached("Total token limit reached.")
    cost_limit = run.limits["max_estimated_cost"]
    if cost_limit is not None:
        if not run.limits["pricing"] or run.usage.get("unpriced_response"):
            raise RunLimitReached("Estimated cost limit requires configured pricing and reported usage.")
        remaining_cost = Decimal(cost_limit) - Decimal(run.usage.get("estimated_cost", "0"))
        if remaining_cost <= 0:
            raise RunLimitReached("Estimated cost limit reached.")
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


def record_artifacts(paths, pull_request_url=""):
    context = active_run.get()
    if context:
        run = context.run
        run.changed_files = list(dict.fromkeys([*run.changed_files, *paths]))
        if pull_request_url:
            run.pull_request_url = pull_request_url


def redact_metadata(value):
    for key in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "GITHUB_TOKEN", "DB_PASSWORD", "DJANGO_SECRET_KEY"):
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
