BuildPilot

An application where a consultant and AI build software together.

BuildPilot is an AI-powered software development platform that helps consultants convert client problems into structured requirements, technical plans and development tasks. AI executes approved development tasks through GitHub tools, while consultants retain control over requirements, code reviews, approvals and bug fixes.

The application combines AI reasoning with controlled backend operations to provide a structured, traceable and human-supervised software development workflow.

1. Project Links

Resource

Link

BuildPilot Source Code

GitHub Repository

AI-Generated Software

buildpilot-demo-output

Live Application

https://buildpilot-umhf.vercel.app

2. Problem Statement

Software development projects often begin with unclear client requirements. Consultants must understand the client's problem, prepare requirements, design technical solutions, divide work into tasks and review the implementation.

BuildPilot simplifies this process by allowing consultants and AI to collaborate throughout the development lifecycle.

The AI assists with planning, code generation and bug fixing, while the consultant remains responsible for approving requirements, technical plans and completed work.

3. Technology Stack

Technology

Purpose

Python 3.11

Backend programming

Django 5.2

Web application framework

PostgreSQL

Persistent relational database

Supabase

Hosted PostgreSQL database

Psycopg

PostgreSQL database connectivity

HTML

Frontend page structure

CSS

Responsive user interface using internal styles

JavaScript

Essential frontend interactions

OpenRouter API

AI model integration

NVIDIA Nemotron 3.5 Super VL

AI reasoning and native tool calling

GitHub REST API

Repository operations and pull requests

Requests

HTTP API communication

Python-dotenv

Environment variable loading

Markdown

Rendering technical plans

Bleach

Sanitizing rendered HTML

Django Test Framework

Automated functional and security testing

Git and GitHub

Version control and source code management

4. AI Model

The application uses one explicitly configured AI model.

Configuration

Value

Model

NVIDIA Nemotron 3.5 Super VL

Exact Model ID

nvidia/nemotron-3.5-super-vl:free

API Provider

OpenRouter

API Endpoint

https://openrouter.ai/api/v1/chat/completions

Configuration File

core/ai_service.py

Pricing Configuration

Free provider requests only

Tool Calling

Native function calling

Automatic Model Switching

Disabled

The model is configured as:

MODEL_NAME = "nvidia/nemotron-3.5-super-vl:free"

Why This Model?

Supports native tool calling.

Supports structured instructions and software development tasks.

Can generate requirements, technical plans and source code.

Successfully integrates with BuildPilot's GitHub tools.

Provides a free model option suitable for development and demonstration.

Where AI Is Used

Understanding client problems.

Asking brainstorming questions.

Generating requirements.

Creating technical plans.

Breaking technical plans into development tasks.

Deciding which repository files to inspect.

Generating and updating source code.

Diagnosing reported bugs.

Generating bug-fix lessons.

Using previously saved project lessons.

OpenRouter requests include zero-cost provider restrictions. The application does not automatically switch to another model when the configured model is unavailable.

5. Application Architecture

flowchart TD
    A[Consultant] --> B[Django Web Application]
    B --> C[Authentication and Workspace Validation]
    C --> D[BuildPilot Workflow]
    D --> E[PostgreSQL on Supabase]
    D --> F[AI Service]
    F --> G[OpenRouter API]
    G --> H[NVIDIA Nemotron Model]
    H --> F
    F --> I[Controlled Tool Execution]
    I --> J[GitHub REST API]
    J --> K[Demo Output Repository]
    I --> L[Run Log]
    L --> E
    K --> M[Human Code Review]
    M --> D
    D --> N[Project Skill]
    N --> F

Architecture Overview

The Django application manages authentication, workspace permissions, project information, task states, approvals and persistent data.

The AI service communicates with OpenRouter and provides the model with a controlled set of tools.

When the model requests a tool, the Django backend validates the operation before executing it through the GitHub REST API.

Execution details are recorded in the Run Log. Generated code is submitted through pull requests for human review rather than directly modifying the main branch.

6. Core Development Workflow

flowchart TD
    A[Client Problem] --> B[AI Brainstorming]
    B --> C[Requirements Document]
    C --> D[Client Approval]
    D --> E[Technical Plan]
    E --> F[Plan Approval]
    F --> G[Task Board]
    G --> H[Ready for AI]
    H --> I[AI Building]
    I --> J[GitHub Branch and Pull Request]
    J --> K[Needs Human Check]
    K --> L{Consultant Review}
    L -->|Approve| M[Done]
    L -->|Send Back| N[Review Feedback]
    N --> H

6.1 Authentication and Workspace Management

Users can register, log in and log out using Django authentication.

Each consultant operates within a workspace. Workspace membership is used to restrict access to project-related records.

6.2 Client and Problem Management

Consultants can create clients and record their business problems.

Each problem acts as the starting point for the software development workflow.

6.3 AI Brainstorming

The AI asks questions to understand the client's problem, expected users, business rules and desired functionality.

Consultants answer these questions through a chat interface.

Brainstorming messages are stored in PostgreSQL so that the conversation can be used during requirements generation.

6.4 Requirements Management

The AI converts the brainstorming conversation into a structured requirements document containing:

Problem Statement

Users

Must Do

Must Not Do

Success Criteria

Open Questions

Consultants can review and edit the generated requirements.

Each saved edit creates a new requirement version, preserving the document's history.

The consultant records client approval before proceeding to technical planning.

6.5 Technical Planning

The AI generates a technical plan from the approved requirements.

The plan describes the proposed database structure, application screens, functionality and implementation order.

Consultants can review and edit the technical plan before approving it.

After approval, the plan is divided into smaller development tasks.

6.6 Task Board

The Task Board organizes development work using six statuses.

Status

Description

Backlog

Task is waiting to be prepared for development

Ready for AI

Task is available for AI execution

AI Building

AI is currently executing the task

Needs Human Check

AI has submitted work for consultant review

Done

Consultant has approved the completed task

Sent Back

Consultant has requested corrections

Consultants can prepare tasks for AI execution and manually start individual tasks or the next available task.

Only human approval can move a task to Done.

6.7 AI Development

When an eligible task is executed:

The backend validates workspace access and task status.

The task moves to AI Building.

The AI receives the task, technical plan and available project lessons.

The AI inspects relevant repository files.

The AI creates an assigned development branch.

The AI generates or modifies source code.

The backend commits and pushes changes through the GitHub API.

A pull request is created.

The task moves to Needs Human Check.

AI-generated software is stored in a separate repository:

buildpilot-demo-output

The AI does not directly modify the BuildPilot application repository.

6.8 Human Review and Rework

Consultants can review the generated work using the task summary, changed files, branch name, pull request and Run Log.

Two review actions are available:

Approve

Accepts the completed work.

Moves the task to Done.

Send Back

Requires a review comment.

Records the requested corrections.

Allows the AI to rework the existing implementation.

Rework uses the existing task branch and pull request rather than creating an unrelated implementation.

Task approval inside BuildPilot and merging a pull request on GitHub are separate human-controlled actions.

7. Bug Reporting and AI Bug Fixing

Consultants can report bugs against development tasks.

A bug report contains:

Bug title.

Associated development task.

Steps to reproduce.

Expected behavior.

Actual behavior.

The AI receives the bug details, relevant project context and saved lessons.

It diagnoses the problem, creates a separate bug-fix branch, updates the relevant source files and submits a pull request.

The consultant reviews the proposed fix and can approve it or send it back with feedback.

Only human approval can mark a bug as Resolved.

Bug-Fixing Workflow

flowchart TD
    A[Report Bug] --> B[Ready for AI]
    B --> C[AI Diagnosis]
    C --> D[New Bug Fix Branch]
    D --> E[Code Changes and Pull Request]
    E --> F[Needs Human Check]
    F --> G{Consultant Review}
    G -->|Approve| H[Resolved]
    G -->|Send Back| I[Review Feedback]
    I --> B
    H --> J[Save Approved Lesson]
    J --> K[Project Skill]
    K --> L[Future AI Runs]

8. Project Skill

BuildPilot maintains a project-specific knowledge document containing lessons learned from previous bug fixes.

When a bug fix is approved, its lesson can be saved to the project's skill document.

The Project Skill page allows consultants to:

View saved lessons.

Edit project instructions.

Save updated content.

Download the project skill as a Markdown file.

Project Skill content is stored in PostgreSQL and can be exported as SKILL.md.

Saved lessons are supplied to subsequent AI builds, rework operations and bug fixes for the same project.

This allows the AI to receive previous project-specific instructions and avoid repeating known mistakes.

9. Tools and Execution Responsibilities

BuildPilot separates AI reasoning from controlled backend operations.

The AI decides what work is required and which available tools to request. The backend validates and executes the requested operations.

9.1 Native AI Tools

Tool

Who Executes It

Why It Is Used

list_files

Django backend

Inspect the repository structure before implementation

read_file

Django backend

Read existing source files and understand the implementation

create_branch

Django backend

Create an isolated AI development or bug-fix branch

commit_and_push

Django backend

Create or update source files and commit changes to the assigned branch

open_pull_request

Django backend

Submit generated changes for human review

These tools are exposed to the model through native function-calling definitions.

The model selects the tools and their arguments, but it does not directly execute GitHub operations.

9.2 AI Reasoning and Backend Responsibilities

Operation

Responsible Component

Purpose

Brainstorming

AI

Understand the client problem

Requirements generation

AI

Convert discussions into structured requirements

Technical planning

AI

Design the proposed implementation

Task generation

AI

Divide the approved plan into development tasks

File selection

AI

Identify relevant source files

Code generation

AI

Produce or modify implementation code

Bug diagnosis

AI

Identify the cause of a reported issue

Lesson generation

AI

Describe how similar issues can be avoided

Authentication

Django backend

Identify authenticated users

Workspace validation

Django backend

Prevent unauthorized project access

Tool validation

Django backend

Enforce repository and branch restrictions

Task selection

Django backend

Select eligible development tasks

Task status updates

Django backend

Maintain controlled workflow states

Lesson persistence

Django backend

Save approved project lessons

Run Log persistence

Django backend

Store execution history

Requirements and plan approval

Human consultant

Confirm the agreed project direction

Code and bug-fix approval

Human consultant

Review and accept AI-generated work

Pull request merging

Human reviewer

Control changes entering the target branch

10. Run Log

Every recorded AI development execution has a Run Log that provides visibility into the execution process.

Run Logs are available for task builds, rework and bug fixes.

Run-Level Information

AI model.

Associated project and task or bug.

Execution type.

Start and completion time.

Total execution duration.

Execution status.

GitHub branch.

Pull request link.

Changed files.

Execution summary.

Whether project lessons were supplied.

Failure information when execution is unsuccessful.

Step-Level Information

Each recorded execution step includes:

Field

Description

Step

Position in the execution sequence

Actor

AI or native backend code

Operation

AI request or tool name

Input

Sanitized operation arguments

Result

Sanitized execution result

Time

Execution timing and duration

Status

Successful or failed operation

The Run Log distinguishes AI reasoning requests from native backend tool operations.

Sensitive information such as API credentials and authentication tokens is excluded from execution logs.

The Run Log provides an auditable history of successful and failed development operations.

11. Manual and Automatic AI Execution

BuildPilot supports manual AI execution through the Task Board.

An opt-in Django management command is also available for automatic task selection.

Run the Next Eligible Task Once

python manage.py run_ai_timer --enable --once

Enable the Five-Minute Timer

python manage.py run_ai_timer --enable

The continuous timer checks for eligible tasks at five-minute intervals.

The timer:

Selects tasks marked Ready for AI.

Follows the configured task ordering.

Avoids projects with an active AI execution.

Uses the same controlled execution workflow as manual runs.

Records execution details in the Run Log.

Stops when an API quota error is encountered.

Press Ctrl+C to stop the continuous timer.

The continuous timer requires a running process. Hosting the application on a serverless platform does not automatically start this process.

12. Database Design

BuildPilot uses PostgreSQL hosted on Supabase for persistent storage.

SQLite is not used.

Model

Purpose

Django User

User authentication

Workspace

Team or consultant workspace

WorkspaceMember

User membership within a workspace

Client

Client information

Problem

Client problem and project context

BrainstormSession

Project brainstorming session

BrainstormMessage

Consultant and AI conversation history

RequirementDocument

Requirements document and approval state

RequirementVersion

Version history of requirements

TechnicalPlan

Technical design and approval state

Task

Development tasks, status and review information

BugReport

Bug details, diagnosis, fixes and lessons

ProjectSkill

Persistent project-specific knowledge

AIRun

AI execution summary and status

AIRunStep

Individual execution steps and tool operations

Project-related records are associated with their respective workspace.

Django ORM is used for database operations and migrations.

13. Security and Safety

Workspace Isolation

BuildPilot validates workspace membership before accessing project-related records.

Workspace checks protect:

Clients and problems.

Brainstorming sessions.

Requirements and requirement versions.

Technical plans.

Development tasks.

Bug reports.

Project skills.

AI execution logs.

Automated tests verify that users from one workspace cannot access or perform unauthorized operations on another workspace's records.

GitHub Safety

AI-generated changes are restricted to the configured demo output repository.

The backend enforces the following restrictions:

AI development branches use the ai/ prefix.

Writes are restricted to the assigned AI branch.

Direct AI writes to main are rejected.

Unauthorized branch operations are rejected.

Repository deletion and branch deletion tools are not exposed to the AI.

Pull requests are submitted for human review.

AI cannot independently mark tasks Done.

AI cannot independently mark bugs Resolved.

Credential Management

Sensitive configuration is loaded from environment variables.

Django secret key.

PostgreSQL credentials.

OpenRouter API key.

GitHub personal access token.

The GitHub token should be a fine-grained personal access token restricted to the demo output repository.

The .env file and local environment files are excluded from Git.

Django DEBUG is disabled by default.

AI Execution Safety

The application uses:

Bounded tool-call execution.

Bounded AI request execution.

API request timeouts.

Zero-cost provider restrictions.

Response validation.

Error handling and status recovery.

Project-level concurrency protection.

Human approval requirements.

The backend prevents two simultaneous execution claims from succeeding for the same project.

14. Project Structure

Buildpilot/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── core/
│   ├── migrations/
│   │
│   ├── management/
│   │   └── commands/
│   │       └── run_ai_timer.py
│   │
│   ├── templates/
│   │   └── core/
│   │       ├── login.html
│   │       ├── signup.html
│   │       ├── home.html
│   │       ├── clients.html
│   │       ├── problems.html
│   │       ├── brainstorm.html
│   │       ├── requirements.html
│   │       ├── technical_plan.html
│   │       ├── task_board.html
│   │       ├── report_bug.html
│   │       ├── bug_reports.html
│   │       ├── bug_detail.html
│   │       ├── project_skill.html
│   │       └── run_log.html
│   │
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── ai_service.py
│   ├── ai_tools.py
│   ├── github_service.py
│   ├── execution.py
│   ├── run_log.py
│   ├── tests.py
│   └── test_ai_errors.py
│
├── manage.py
├── requirements.txt
├── .gitignore
└── README.md

Important Backend Files

File

Responsibility

core/models.py

Database models and relationships

core/views.py

Application workflows, permissions and user actions

core/forms.py

Form validation

core/ai_service.py

OpenRouter integration, AI prompts and execution limits

core/ai_tools.py

Native tool definitions and dispatch

core/github_service.py

Controlled GitHub REST API operations

core/execution.py

Task execution, concurrency and failure recovery

core/run_log.py

Structured execution logging

core/tests.py

Functional, workflow and security tests

core/test_ai_errors.py

AI provider error-handling tests

run_ai_timer.py

Automatic task selection and execution

15. Installation and Local Setup

Prerequisites

Python 3.11

Git

PostgreSQL database hosted on Supabase

OpenRouter API key

GitHub account

Fine-grained GitHub personal access token

Step 1: Clone the Repository

git clone https://github.com/Nikhilkumar3065/Buildpilot.git
cd Buildpilot

Step 2: Create a Virtual Environment

python -m venv venv

Activate the virtual environment on Windows PowerShell:

.\venv\Scripts\Activate.ps1

For Linux or macOS:

source venv/bin/activate

Step 3: Install Dependencies

pip install -r requirements.txt

Step 4: Configure Environment Variables

Create a .env file in the project root.

DJANGO_SECRET_KEY=your_django_secret_key
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=your_supabase_database_host
DB_PORT=5432

OPENROUTER_API_KEY=your_openrouter_api_key

GITHUB_TOKEN=your_fine_grained_github_token
GITHUB_OWNER=your_github_username
GITHUB_REPO=buildpilot-demo-output

Replace the placeholder values with your own configuration.

Use the PostgreSQL connection details provided by Supabase, including the appropriate host, username and port for the selected connection method.

Do not commit the .env file or expose credentials in screenshots, logs or documentation.

Step 5: Configure GitHub Access

Create a separate repository for AI-generated software.

For the BuildPilot demonstration, the repository is:

buildpilot-demo-output

Initialize the repository with a main branch and README.

Create a fine-grained GitHub personal access token restricted to that repository with the following permissions:

Permission

Access

Contents

Read and Write

Pull Requests

Read and Write

Metadata

Read

Configure the repository owner, repository name and token in .env.

Step 6: Apply Database Migrations

python manage.py migrate

Step 7: Run Django Checks

python manage.py check

Step 8: Start the Application

python manage.py runserver

Open:

http://127.0.0.1:8000/

Register a user account or log in with an existing account.

16. Using BuildPilot

Register or log in.

Create a client.

Record the client's problem.

Start AI brainstorming.

Answer the AI's questions.

Generate the requirements document.

Review and edit the requirements.

Record client approval.

Generate and approve the technical plan.

Open the generated Task Board.

Move a task to Ready for AI.

Start the AI execution.

Review the generated GitHub branch and pull request.

Approve the task or send it back with feedback.

Report bugs when necessary.

Review AI-generated bug fixes.

Save approved lessons in the Project Skill.

Inspect execution details in the Run Log.

17. Demonstration Project — Scope Guard

Scope Guard is the demonstration software project developed through BuildPilot.

Business Problem

Small software agencies frequently receive additional client requests after the original project scope has been agreed upon.

Consultants need a simple way to identify whether a new request belongs to the original project scope or requires a separate discussion.

Proposed Scope Guard Functionality

Manage clients and projects.

Maintain included and excluded scope items.

Maintain project development tasks.

Record new client requests.

Classify requests using simple keyword matching.

Provide a classification explanation.

Allow consultants to override classifications.

Track the review status of client requests.

Request Classification

Classification

Meaning

In Scope

Request matches agreed included scope

Extra Scope

Request matches excluded scope

Needs Manual Review

Request has conflicting matches or insufficient information

Scope Guard's approved technical direction uses Django, PostgreSQL, HTML and internal CSS.

The Scope Guard requirements and technical plan were generated through BuildPilot, reviewed by the consultant and divided into 26 development tasks.

The generated implementation is stored separately from the BuildPilot application.

Scope Guard AI Output Repository

Verified AI Development Activity

Four distinct Scope Guard development tasks produced code changes and pull request links:

Task

Generated Work

Task 29

Project setup and dependency requirements

Task 30

Django project and core application initialization

Task 31

Environment-based settings configuration

Task 32

Django authentication and related templates

The project also demonstrated AI rework and bug-fix execution.

These results demonstrate BuildPilot's code-generation workflow. They do not represent a claim that all 26 Scope Guard tasks or the complete Scope Guard application have been finished.

18. Actual AI Execution Results

The NVIDIA model was verified through normal API requests, native tool calling and BuildPilot's development workflow.

Six successful AI development executions were recorded.

Run

Execution

Result

1

Task 29 — Initial project setup

Successful

2

Task 30 — Django initialization

Successful

3

Task 30 — Rework after human feedback

Successful

4

Task 31 — Environment configuration

Successful

5

Bug 2 — Django settings security fix

Successful

6

Task 32 — Authentication implementation

Successful

7

Automatic timer execution of Task 33

Stopped due to HTTP 429

Human Feedback Demonstration

The initial Django implementation used SQLite.

The consultant sent the task back with feedback requiring PostgreSQL and environment-based database credentials.

The AI updated the existing branch and pull request to use PostgreSQL.

This demonstrated the human review and AI rework workflow.

Bug Fix and Lesson Demonstration

A bug was reported concerning a hardcoded Django secret key and enabled DEBUG setting in the generated project.

The AI generated a security-related fix on a separate branch and created a pull request.

A project lesson was generated concerning environment-based secrets and secure configuration.

A subsequent AI development run recorded that project lessons were supplied to the model.

Run Log Demonstration

Run 6 recorded:

14 successful native tool calls.

Five changed files.

AI-generated development branch.

Pull request information.

Project lessons supplied to the AI.

Individual execution steps and timing.

The successful executions and failed quota-limited execution are retained in the application's Run Log.

19. Testing and Verification

BuildPilot uses Django's automated testing framework with PostgreSQL.

External AI and GitHub operations are mocked during automated regression testing to avoid consuming API quota or modifying repositories.

Run Automated Tests

python manage.py test

Check Database Migrations

python manage.py makemigrations --check --dry-run
python manage.py showmigrations

Check Application Configuration

python manage.py check

Latest Test Results

Result

Count

Tests Executed

46

Tests Passed

46

Tests Failed

0

Tests Skipped

0

All 46 test assertions passed on PostgreSQL.

The test command encountered a database teardown issue because some PostgreSQL connections remained open. The disposable test databases were subsequently removed separately.

Verified Test Coverage

Area

Verification

Authentication

Protected pages and AI execution require authentication

Workspace isolation

Tested cross-workspace access and modification attempts are blocked

Requirements

Versioning and approval workflows

Technical planning

Approved plan and task workflows

Task execution

Controlled execution and status transitions

Human approval

AI cannot independently mark tasks Done

Bug workflow

Human approval and lesson persistence

Project Skill

Lesson saving and reuse

GitHub restrictions

Unauthorized branch writes are rejected

Run Logs

Structured execution records and workspace isolation

API errors

Provider errors, timeouts and quota handling

Timer

Task ordering, busy-project exclusion and failure recovery

Concurrency

Only one simultaneous claim succeeds for a project

Configuration

Environment-based credentials and exact model consistency

Additional checks confirmed:

Django system checks passed.

No pending database migrations.

All nine core migrations applied.

Dependency consistency checks passed.

Git diff whitespace checks passed.

Static collection dry run passed.

20. Error Handling

BuildPilot handles failures that can occur during AI and GitHub operations.

Examples include:

Missing or invalid API credentials.

AI provider unavailability.

Request timeouts.

Invalid AI responses.

GitHub operation failures.

Tool-call limit exhaustion.

Unauthorized branch operations.

HTTP 429 quota and rate-limit errors.

Handled execution failures are recorded in the Run Log.

When an AI task fails, the backend restores an appropriate task state so the consultant can retry the operation.

During the actual timer verification, Task 33 encountered HTTP 429 because the free AI quota was exhausted.

The timer stopped, the failed execution was recorded and Task 33 returned to Ready for AI.

21. What Broke and How It Was Fixed

Issue

Resolution

AI execution exceeded its tool-call limit

Improved bounded execution and failure handling

AI-generated Django settings used SQLite

Human feedback instructed the AI to use PostgreSQL

Generated code contained insecure development settings

Reported the issue through the bug workflow and generated a fix PR

Free AI provider became unavailable

Selected and verified one exact free tool-calling NVIDIA model

Non-JSON HTTP 429 responses

Corrected quota handling to recognize the HTTP status before relying on JSON parsing

AI quota exhausted during timer execution

Stopped execution safely and restored the task status

Outdated Project Skill message

Updated the interface to describe implemented lesson reuse

Incorrect Run Log separators

Corrected the display formatting

Missing static collection configuration

Added Django STATIC_ROOT

22. Deployment

Use the repository root as the Vercel project root. Vercel detects Django from `manage.py` and uses `config/wsgi.py`. With `STATIC_ROOT` configured, Vercel collects Django static assets automatically. Use Supabase PostgreSQL for persistent data and verify that the target database is migrated before inviting reviewers. [Vercel Django deployment guide](https://vercel.com/docs/frameworks/full-stack/django)

Set these variables in the Vercel environment used for the demonstration. Use exact hostnames and origins for each environment. Give the URL only to reviewers and use existing accounts with workspace membership.

```dotenv
DJANGO_PRODUCTION=True
DJANGO_DEBUG=False
DJANGO_SIGNUP_ENABLED=False
DJANGO_SECRET_KEY=<unique secret>
DJANGO_ALLOWED_HOSTS=<your-demo-project>.vercel.app
DJANGO_CSRF_TRUSTED_ORIGINS=https://<your-demo-project>.vercel.app
DJANGO_TRUST_PROXY_SSL_HEADER=False
DB_NAME=<database name>
DB_USER=<database user>
DB_PASSWORD=<database password>
DB_HOST=<PostgreSQL hostname>
DB_PORT=<PostgreSQL port>
OPENROUTER_API_KEY=<OpenRouter key>
GITHUB_TOKEN=<token restricted to the demo output repository>
GITHUB_OWNER=Nikhilkumar3065
GITHUB_REPO=buildpilot-demo-output
```

Production mode forces DEBUG off, enables HTTPS redirects and secure session and CSRF cookies, and uses one hour of host-only HSTS with preload disabled. Local HTTP development and signup retain their defaults. With signup disabled, the backend refuses registration and existing users can still sign in.

Vercel documents `X-Forwarded-Proto` as the forwarded protocol. Its request-header reference does not explicitly guarantee that a caller-supplied value is discarded in every proxy setup. Django requires that guarantee before trusting it. Leave `DJANGO_TRUST_PROXY_SSL_HEADER=False` when the WSGI request already reports HTTPS correctly. If HTTPS loops, verify that the trusted proxy discards caller-supplied values and sets the real scheme before enabling the flag. Verify HTTP-to-HTTPS redirection, HTTPS login with CSRF protection, secure cookies, and HSTS on the intended deployment. [Vercel request headers](https://vercel.com/docs/headers/request-headers#x-forwarded-proto) · [Django proxy SSL requirements](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header)

`vercel.json` sets the Django function's duration to **300 seconds**, the Hobby maximum with Fluid Compute. Builds and bug fixes make multiple synchronous OpenRouter and GitHub requests. OpenRouter's 120-second timeout applies to an individual request, so a run can exceed the function limit. For the hosted demonstration, use existing Run Logs to show completed AI runs and run new long AI jobs from a compatible process outside the web function. [Vercel Functions limits](https://vercel.com/docs/functions/limitations#max-duration)

A future web execution safeguard could stop starting external operations around 240 seconds, cap each operation by the remaining time, and reserve time for database and Run Log cleanup. That is a proposed soft deadline, not an end-to-end guarantee or a configured limit. Hard termination can still leave a task or bug claimed and GitHub changes partially written. Before retrying, confirm the original run has stopped and reconcile the Run Log, branch and pull request with the task or bug status. A durable worker and reconciliation would be needed for unattended recovery.

The existing five-minute command, `python manage.py run_ai_timer --enable`, requires a continuously running compatible process outside Vercel's normal serverless request lifecycle. Vercel Hobby Cron has a daily minimum interval and does not replace this process. [Vercel Cron limits](https://vercel.com/docs/schedules/cron-jobs/usage-and-pricing)

23. Known Limitations
Automatic Timer Hosting

The five-minute timer is implemented and its task selection, concurrency protection and quota recovery have been tested.

Successful timer-driven code generation remains unverified because the actual execution encountered the provider quota limit.

Continuous scheduling requires a compatible running process outside the normal serverless request lifecycle.

An unexpected process termination may leave an execution claimed and require manual reconciliation.

Shared Output Repository

Application records are isolated by workspace.

The current configuration uses one shared demo output repository. Separate repository provisioning for each workspace is not implemented.

Generated Software Review

AI-generated source code requires human review and application-level testing before production use.

The four distinct Scope Guard task builds have generated code changes and pull request links. Independent review of all generated pull requests and complete Scope Guard runtime testing remain pending.

24. Conclusion

BuildPilot demonstrates a human-supervised AI software development workflow that connects client requirements, technical planning, controlled code generation, GitHub collaboration, human review, bug fixing and persistent project knowledge.

The application separates AI decision-making from backend execution, maintains workspace-level access control and records development operations through structured Run Logs.

The consultant remains responsible for approving requirements, reviewing generated code and accepting completed work.
