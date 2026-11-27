import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from time import monotonic

from django.utils import timezone

from .models import AIRun
from .skill_service import DEFAULT_SKILL_CONTENT


active_run = ContextVar("active_ai_run", default=None)


@contextmanager
def observe_run(problem, item, run_type, branch, model):
    run = AIRun.objects.create(
        workspace_id=problem.workspace_id, problem=problem, branch=branch,
        model=model, run_type=run_type,
        **({"bug": item} if run_type == "bug" else {"task": item}),
    )
    token = active_run.set(run)
    started = monotonic()
    try:
        yield run
    except BaseException as error:
        run.status = "failed"
        run.summary = str(error) if type(error).__name__ == "AIQuotaExceeded" else (
            f"Execution stopped ({type(error).__name__}). See the recorded steps."
        )
        raise
    finally:
        active_run.reset(token)
        run.finished_at = timezone.now()
        run.duration_ms = int((monotonic() - started) * 1000)
        run.tool_call_count = run.steps.filter(actor="native").count()
        run.save()


def record_lessons(content):
    run = active_run.get()
    if run:
        run.used_lessons = bool(content.strip() and content.strip() != DEFAULT_SKILL_CONTENT.strip())


def redact_metadata(value):
    for key in ("OPENROUTER_API_KEY", "GITHUB_TOKEN", "DB_PASSWORD", "DJANGO_SECRET_KEY"):
        secret = os.getenv(key)
        if secret:
            value = value.replace(secret, "[redacted]")
    return re.sub(r"(?:gh[pousr]_|github_pat_|sk-or-v1-)[A-Za-z0-9_-]+", "[redacted]", value)


def record_step(actor, name, started, *, inputs=None, outputs=None, error=""):
    run = active_run.get()
    if run:
        run.steps.create(
            actor=actor, name=name,
            inputs={key: redact_metadata(value)[:255] for key, value in (inputs or {}).items()},
            outputs=outputs or {},
            success=not error, error=error, duration_ms=int((monotonic() - started) * 1000),
        )


def changed_paths(tool_results):
    return list(dict.fromkeys(
        redact_metadata(result["result"]["content"]["path"])
        for result in tool_results
        if result.get("success") and result.get("tool") == "commit_and_push"
        and isinstance(result.get("result", {}).get("content"), dict)
        and isinstance(result["result"]["content"].get("path"), str)
        and result["result"]["content"]["path"]
    ))
