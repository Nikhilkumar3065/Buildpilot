# BuildPilot

BuildPilot is a Django app for consultants who turn a client problem into requirements, a technical plan, and development tasks. OpenRouter assists with planning, implementation and bug fixes. Django enforces workspace ownership and workflow state. Humans approve requirements, plans, task changes and bug fixes.

## Setup

Use Python 3.11 and PostgreSQL. Supabase is supported through the PostgreSQL connection settings.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a local, untracked `.env` file.

```dotenv
DJANGO_SECRET_KEY=
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=
DB_USER=
DB_PASSWORD=
DB_HOST=
DB_PORT=5432
OPENROUTER_API_KEY=
GITHUB_TOKEN=
GITHUB_OWNER=Nikhilkumar3065
GITHUB_REPO=buildpilot-demo-output
```

Set `GITHUB_REPO` to the repository name. Use a GitHub token scoped to the configured demo repository with the permissions needed for contents and pull requests.

```powershell
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/. New users can sign up and create a workspace. Returning users can sign in at `/login/` and sign out from the workspace home page.

## Workflow and architecture

- `config/` holds Django settings and root routes. `core/` contains models, migrations, views, templates and tests.
- Create a client and problem, brainstorm with AI, then edit and approve versioned requirements and a technical plan. Plan approval creates ordered tasks.
- Move a task from Backlog to Ready for AI. **Run AI** starts the selected task. **Run Next AI Task** selects the first eligible task by task order, then ID.
- `core/execution.py` coordinates manual and timer task execution. Task builds, rework, and bug fixes use a common project claim protected by a PostgreSQL row lock. The claim commits before provider requests begin.
- `core/ai_service.py` uses `openrouter/free`. Build runs allow up to 12 OpenRouter requests and 20 GitHub tool calls. Bug runs reserve one of the requests for an optional diagnosis and lesson summary. OpenRouter requests have a 60-second Requests timeout, and GitHub requests have a 30-second timeout. HTTP 429 aborts the current build without retrying.
- The AI chooses tools and proposes changes. `core/ai_tools.py` validates tool requests and `core/github_service.py` performs repository discovery, file reads, branch creation, commits and PR creation. Writes target the assigned `ai/` branch. Django verifies tool results and moves the task to human review.
- A human can approve or return a task with feedback. Rework uses the existing branch and PR. BuildPilot task approval changes the workflow state. PR merging is a separate GitHub action.
- Bug fixes run on a separate AI branch and require human review. Approved bug fixes can add a lesson to the editable, downloadable Project Skill File. Subsequent task and bug runs include that project guidance.

## Automatic execution

Once live OpenRouter and GitHub calls are approved, start the timer from a separate terminal.

```powershell
python manage.py run_ai_timer --enable
```

The command checks immediately, then starts at most one ready task on each five-minute tick. Empty queues make no provider requests. A task that exceeds the interval finishes before the next check. The timer exits on an OpenRouter quota error. `--once` runs one check and exits. Omit `--enable` to keep live execution disabled.

## Run Logs

Open **Run Log** from the project task board. The history and detail pages show task builds, rework and bug fixes, with status, model, timing, lesson usage, branch and PR details. Steps distinguish model calls from native tool handling. Logs store operation metadata and outcomes while omitting raw prompts, file contents, headers, and hidden reasoning. Task review shows a summary and changed paths based on successful GitHub responses. Review the diff and test the behavior before approving.

## Tests

Use a PostgreSQL account with access to a test database. The test suite uses mocked OpenRouter and GitHub responses. `--keepdb` preserves the Django test database between runs.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test core --keepdb
```

The PostgreSQL run passed 31 of 32 cases. The bug integration case failed with an incomplete mock response. After adding the required response fields, that case passed on rerun. Django checks and the migration drift check passed.

## Limitations and demo verification

- Workspaces isolate application records. GitHub operations share one application-level output repository, so that repository is not a separate security boundary for each workspace.
- Handled run failures restore the previous status. Abrupt process termination can leave an active claim that requires operator investigation. Check provider activity and repository state before intervening.
- Free-model availability and quota vary. A GitHub commit and PR confirm submitted changes, while human review and functional testing determine whether they work.
- Scope Guard is the separate demo for included and excluded requirements, tasks, and classifying incoming client requests. Verify the existing demo PRs and generated files, confirm three distinct task implementations, and complete the demo using approved live BuildPilot runs. The live demo and live bug workflow are pending verification.


## Development checklist

| Tasks | Status |
| --- | --- |
| 1?4 ? Timer, shared claim, task transitions and quota controls | Implemented locally |
| 5?10 ? Review evidence, Run Log persistence, history and detail | Implemented locally |
| 11 ? Verify three live AI-generated tasks | Blocked on live quota and execution approval |
| 12?14 ? Bug fixes, human review and reusable lessons | Implemented locally, live verification pending |
| 15 ? Verify and finish Scope Guard using BuildPilot | Blocked on external repository verification and approved live runs |
| 16 ? Django checks, migration checks and automated regression tests | Passed across the PostgreSQL suite and the corrected bug fixture rerun |
| 17 ? Setup, workflow documentation and local commits | Complete locally |
