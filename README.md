# BuildPilot

### A Collaborative Software Development Platform for Consultants and AI

BuildPilot is an AI-powered software development platform where consultants and artificial intelligence work together to transform client problems into structured requirements, technical plans, development tasks, and GitHub pull requests.

The platform combines AI-assisted development with human supervision, workspace isolation, automated GitHub operations, bug fixing, project-specific learning, and execution transparency.

Python ,Django ,PostgreSQL , Gemini ,Supabase , Vercel , Tests

---

## Table of Contents

1. [Project Links](#1-project-links)
2. [Project Objective](#2-project-objective)
3. [Technology Stack](#3-technology-stack)
4. [AI Model](#4-ai-model)
5. [System Architecture](#5-system-architecture)
6. [Complete Application Workflow](#6-complete-application-workflow)
7. [Core Features](#7-core-features)
8. [Tools Table](#8-tools-table)
9. [AI Tool Calling Architecture](#9-ai-tool-calling-architecture)
10. [Database Design](#10-database-design)
11. [Project Structure](#11-project-structure)
12. [Installation and Local Setup](#12-installation-and-local-setup)
13. [Environment Variables](#13-environment-variables)
14. [Security Implementation](#14-security-implementation)
15. [Demonstration Project: Scope Guard](#15-demonstration-project-scope-guard)
16. [Demonstrated AI Execution Results](#16-demonstrated-ai-execution-results)
17. [Testing and Validation](#17-testing-and-validation)
18. [Error Handling](#18-error-handling)
19. [What Broke and How I Fixed It](#19-what-broke-and-how-i-fixed-it)
20. [Production Deployment](#20-production-deployment)
21. [Running the Application](#21-running-the-application)
22. [Key Design Principles](#22-key-design-principles)
23. [Project Implementation Summary](#23-project-implementation-summary)
24. [Learning Outcomes](#24-learning-outcomes)
25. [Conclusion](#25-conclusion)
26. [Developer](#26-developer)

---

## 1. Project Links

| Resource | Link |
| --- | --- |
| Live Application | [BuildPilot Live](https://buildpilot-umhf.vercel.app) |
| GitHub Repository | [BuildPilot Source Code](https://github.com/Nikhilkumar3065/Buildpilot) |
| AI-Generated Demo Repository | [Demo Output Repository](https://github.com/Nikhilkumar3065/buildpilot-demo-output) |
| AI Provider | [Google AI Studio](https://aistudio.google.com/) |
| Database Provider | [Supabase](https://supabase.com) |
| Deployment Platform | [Vercel](https://vercel.com) |

---

## 2. Project Objective

Traditional software development requires consultants and developers to manually understand client problems, prepare requirements, design technical solutions, implement features, and review code.

BuildPilot simplifies this process by providing a collaborative environment where AI assists with software development while consultants maintain control over important decisions.

### Main Objectives

- Understand client problems through AI-assisted brainstorming.
- Convert discussions into structured requirements.
- Maintain requirement versions and client approvals.
- Generate technical implementation plans.
- Break technical plans into smaller development tasks.
- Allow AI to implement tasks using GitHub tools.
- Maintain human control over task completion.
- Support bug reporting and AI-assisted bug fixing.
- Store project-specific lessons for future AI executions.
- Provide transparent execution logs.
- Maintain secure workspace-level data isolation.

---

## 3. Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Backend programming |
| Django | Web application framework |
| PostgreSQL | Relational database |
| Supabase | Cloud PostgreSQL hosting |
| HTML5 | Frontend structure |
| CSS3 | Responsive user interface |
| JavaScript | Frontend interactions |
| Gemini API | AI model integration |
| Gemini 3.5 Flash Lite | AI reasoning and tool calling |
| GitHub REST API | Repository operations |
| Python Requests | External API communication |
| Python Dotenv | Environment variable management |
| Markdown | Technical documentation rendering |
| Bleach | HTML sanitization |
| Vercel | Cloud deployment |
| Git | Version control |

The application uses PostgreSQL as its database without an SQLite fallback.

---

## 4. AI Model

BuildPilot integrates directly with Google's Gemini API using its OpenAI-compatible Chat Completions endpoint.

### Model Configuration

| Property | Details |
| --- | --- |
| Model | Gemini 3.5 Flash Lite |
| Exact Model ID | `gemini-3.5-flash-lite` |
| Provider | Google Gemini |
| Authentication | `GEMINI_API_KEY` |
| Tool Calling | Native function calling |
| API Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` |

The same model supports brainstorming, requirements, technical planning, task generation, implementation, rework, bug diagnosis, and lesson generation.

BuildPilot preserves tool-call identifiers and provider-specific assistant metadata, including thought signatures, across multi-step tool interactions.

The model can be accessed using Gemini's free tier, subject to provider quotas. Estimated costs are calculated separately from actual provider billing.

### AI Responsibilities

| Operation | Responsibility |
| --- | --- |
| Brainstorming | Understand client problems |
| Requirements Generation | Generate structured requirements |
| Technical Planning | Generate implementation plans |
| Task Generation | Divide plans into development tasks |
| Code Generation | Generate implementation code |
| Tool Calling | Request repository operations |
| Rework | Address human review feedback |
| Bug Diagnosis | Analyze reported defects |
| Bug Fixing | Generate implementation corrections |
| Lesson Generation | Generate reusable project knowledge |

---

## 5. System Architecture

```mermaid
flowchart TD
    A[Consultant] --> B[BuildPilot Web Application]
    B --> C[Django Backend]
    C --> D[Supabase PostgreSQL]
    C --> E[Gemini API]
    E --> F[Gemini 3.5 Flash Lite]
    F --> G[AI Tool Calling]
    G --> H[GitHub Service]
    H --> I[Demo Output Repository]
    I --> J[AI Branch and Pull Request]
    J --> K[Human Review]
    K --> L[Task Approval or Send Back]
    C --> M[Run Logs]
    C --> N[Project Skill]
```

The Django backend manages application logic, authentication, database operations, workspace permissions, AI communication, GitHub execution, and human review.

The AI model generates decisions and implementation content, while deterministic Python functions perform controlled operations.

---

## 6. Complete Application Workflow

```mermaid
flowchart TD
    A[Create Client] --> B[Describe Client Problem]
    B --> C[AI Brainstorming]
    C --> D[Generate Requirements]
    D --> E[Edit and Version Requirements]
    E --> F[Client Approval]
    F --> G[Generate Technical Plan]
    G --> H[Approve Technical Plan]
    H --> I[Generate Development Tasks]
    I --> J[Ready for AI]
    J --> K[AI Implementation]
    K --> L[GitHub Pull Request]
    L --> M[Human Review]
    M --> N{Review Decision}
    N -->|Approve| O[Done]
    N -->|Send Back| P[Review Feedback]
    P --> K
    O --> Q[Bug Reporting]
    Q --> R[AI Bug Fix]
    R --> S[Human Bug Review]
    S --> T[Project Skill Update]
    T --> K
```

---

## 7. Core Features

### 7.1 User Authentication

BuildPilot provides Django-based user authentication.

Features include:

- User registration.
- User login.
- User logout.
- Secure password hashing.
- Session-based authentication.
- Protected application pages.
- Workspace creation during registration.
- Configurable public registration.

Authentication uses Django's built-in authentication system.

### 7.2 Workspace Management

Each consultant operates within an assigned workspace.

Workspace isolation ensures that application records are associated with the appropriate workspace.

Workspace-scoped resources include:

- Clients.
- Client problems.
- Brainstorming sessions.
- Requirements.
- Technical plans.
- Development tasks.
- Bug reports.
- Project skills.
- AI execution logs.

Backend permission checks validate workspace ownership before allowing access or modifications.

### 7.3 Client Management

Consultants can create and manage client information.

Client records contain:

| Field | Description |
| --- | --- |
| Client Name | Name of the client |
| Client Email | Client contact email |
| Workspace | Associated workspace |
| Creation Timestamp | Client record creation time |

Client information is stored in PostgreSQL.

### 7.4 Client Problem Management

Consultants can record business problems received from clients.

Each problem is associated with a client and workspace.

The problem description becomes the starting point for the AI-assisted software development workflow.

### 7.5 AI Brainstorming

BuildPilot provides an interactive brainstorming interface where AI and consultants discuss client problems.

The AI assists by:

- Asking clarification questions.
- Identifying business requirements.
- Understanding expected functionality.
- Identifying project constraints.
- Clarifying project scope.
- Understanding success criteria.

Consultants respond to AI questions and provide additional context.

Brainstorming messages are stored in the database to maintain conversation history.

### 7.6 Requirements Generation

BuildPilot converts brainstorming conversations into structured requirement documents.

Each requirement document contains six sections:

| Section | Description |
| --- | --- |
| Problem Statement | Business problem to be solved |
| Users | Intended application users |
| Must Do | Required application functionality |
| Must Not Do | Restrictions and excluded functionality |
| Success Criteria | Expected outcomes |
| Open Questions | Questions requiring clarification |

Requirements are written in understandable language so consultants and clients can review them.

### 7.7 Requirement Version Control

Requirement changes are maintained as separate versions.

Features include:

- Initial requirement generation.
- Requirement editing.
- Automatic version creation.
- Requirement history.
- Draft status.
- Client approval.
- Approval timestamps.

The versioning system preserves previous requirement information instead of overwriting the entire history.

### 7.8 Technical Plan Generation

After requirements are approved, AI generates a technical implementation plan.

The technical plan can include:

- Application architecture.
- Database design.
- Database relationships.
- Application screens.
- Backend functionality.
- Validation requirements.
- Development sequence.
- Security requirements.
- Testing requirements.

Consultants can review and edit the technical plan before approval.

### 7.9 Automatic Task Generation

Approved technical plans are converted into smaller development tasks.

Each task contains:

- Task title.
- Task description.
- Task execution order.
- Current status.
- Associated technical plan.
- Workspace information.
- AI branch information.
- Pull request information.
- Human review feedback.

This allows larger software projects to be implemented through manageable development steps.

### 7.10 Kanban Task Board

BuildPilot provides a visual task board with six workflow statuses.

| Status | Description |
| --- | --- |
| Backlog | Task is available for future development |
| Ready for AI | Task is approved for AI execution |
| AI Building | AI implementation is in progress |
| Needs Human Check | AI implementation is available for review |
| Done | Task has been approved by a human |
| Sent Back | Task requires corrections based on feedback |

```mermaid
flowchart LR
    A[Backlog] --> B[Ready for AI]
    B --> C[AI Building]
    C --> D[Needs Human Check]
    D -->|Approve| E[Done]
    D -->|Send Back| F[Sent Back]
    F --> C
```

The task board supports task organization, AI execution, human review, and feedback-based rework.

### 7.11 AI Task Execution

When a task is ready for AI, BuildPilot prepares the task context and sends it to the configured AI model.

The AI receives relevant information such as:

- Client problem.
- Approved requirements.
- Approved technical plan.
- Task description.
- Existing repository information.
- Project-specific lessons.
- Previous review feedback, when applicable.

The AI determines which tools are required to implement the task.

Controlled Python functions execute the requested GitHub operations.

### 7.12 GitHub Integration

AI pull requests require a short plain-English summary and a validated risk level of low, medium, or high. Both are included in the GitHub description, the changes review, and the Run Log. Task rework updates the existing pull request description.

Select an active workspace reviewer with an email address in AI Settings. Set a member's account email in Django admin if it is missing. BuildPilot requests human review once per review-ready PR head and records SMTP acceptance or failure in the Run Log and changes review. Set `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL` in the local environment and on Vercel. The default port is 587 with STARTTLS.

BuildPilot integrates with GitHub through the GitHub REST API.

Supported operations include:

- Listing repository files.
- Reading existing files.
- Creating AI-specific branches.
- Creating and updating files.
- Committing generated code.
- Pushing changes.
- Creating pull requests.

AI-generated code is written to a separate demonstration repository.

**Demo Repository:**

https://github.com/Nikhilkumar3065/buildpilot-demo-output

AI task branches follow a controlled naming convention.

AI operations are restricted to assigned AI branches.

Direct AI writes to the main branch are prohibited.

### 7.13 Human Review

BuildPilot follows a human-in-the-loop development approach.

After successful AI implementation, the task moves to **Needs Human Check**.

The consultant can review:

- AI implementation summary.
- Generated or modified files.
- GitHub branch.
- Pull request.
- Execution logs.

| Review Action | Result |
| --- | --- |
| Approve | Marks the reviewed task as Done |
| Send Back | Returns the task for correction with feedback |

Only a human can mark a task as Done.

Task approval inside BuildPilot and pull request merging inside GitHub are separate human-controlled operations.

### 7.14 Feedback-Based Rework

If the generated implementation does not satisfy the approved requirements, the consultant can send the task back.

Review comments are stored in the database.

During rework, AI receives the review feedback and updates the existing task branch and pull request.

This allows implementation corrections without unnecessarily creating a new pull request for the same task.

### 7.15 Bug Reporting

Consultants can report bugs against development tasks.

A bug report contains:

| Field | Description |
| --- | --- |
| Bug Title | Short description of the defect |
| Steps to Reproduce | Instructions for reproducing the issue |
| Expected Behavior | Correct application behavior |
| Actual Behavior | Observed incorrect behavior |
| Associated Task | Development task related to the bug |
| Bug Status | Current bug workflow state |
| AI Diagnosis | AI-generated analysis of the issue |
| Human Review Feedback | Consultant feedback on the proposed fix |

Bug reports are maintained separately from development tasks.

### 7.16 AI Bug Fixing

BuildPilot checks the GitHub pull request diff for an added or updated Python regression test. A fix without a verified test change is flagged **Needs human** for corrective rework. GitHub CI results require a separate review.

Install the trusted `.github/workflows/buildpilot-regression.yml` workflow in the **demo output repository**. Its pull-request run must report a successful **Regression tests** job containing a successful **Run regression tests** step for the PR head. The GitHub integration needs read access to Actions. Review and merge the passing PR in GitHub, then choose **Approve Fix** in BuildPilot to resolve the bug and save its lesson. The Run Log records the verified head, merge, and lesson outcome.

BuildPilot allows AI to analyze and implement bug fixes.

The bug-fixing workflow includes:

1. Consultant reports a bug.
2. Bug is marked ready for AI.
3. AI receives the bug details and project context.
4. AI analyzes relevant repository files.
5. AI creates a dedicated bug-fix branch.
6. AI implements the correction.
7. AI commits the changes.
8. AI creates a pull request.
9. Consultant reviews the proposed fix.
10. Consultant approves the fix or sends it back.

```mermaid
flowchart TD
    A[Report Bug] --> B[Ready for AI]
    B --> C[AI Diagnosis]
    C --> D[Create Bug Fix Branch]
    D --> E[Generate and Commit Fix]
    E --> F[Create Pull Request]
    F --> G[Needs Human Check]
    G --> H{Human Review}
    H -->|Approve| I[Resolved]
    H -->|Send Back| J[Review Feedback]
    J --> C
    I --> K[Save Project Lesson]
    K --> L[Supply Lesson to Future AI Runs]
```

AI cannot independently mark a bug as resolved.

### 7.17 Project Skill

Project Skill provides persistent project-specific learning.

When an AI-generated bug fix is approved, its associated lesson can be saved into the project skill.

Examples of project lessons include:

- Follow the approved database technology.
- Do not hardcode sensitive credentials.
- Preserve existing project functionality.
- Follow project-specific implementation requirements.
- Avoid repeating previously identified mistakes.

Project skills are stored in PostgreSQL and supplied as context during subsequent AI task executions, rework, and bug fixes.

Consultants can also review, edit, and download project skills.

### 7.18 AI Run Logs

BuildPilot records AI execution activity through detailed run logs.

| Recorded Information | Description |
| --- | --- |
| AI Model | Model used during execution |
| Execution Type | Build, rework, or bug fix |
| Start Time | Execution starting timestamp |
| Completion Time | Execution finishing timestamp |
| Execution Duration | Recorded execution time |
| Tool Names | Tools requested during execution |
| Tool Inputs | Sanitized tool arguments |
| Tool Results | Results of executed operations |
| Execution Status | Result of the AI execution |
| AI Summary | AI-generated implementation summary |
| GitHub Branch | Associated AI branch |
| Pull Request URL | Generated GitHub pull request |
| Error Information | Recorded execution errors |
| Project Lessons | Project-specific lesson context |
| Token Usage | Input, output, and total tokens |
| Estimated Cost | Pricing-based execution estimate |
| Request Attempts | Individual provider request attempts |
| Execution Limits | Configured run budget snapshot |

The Run Log distinguishes AI reasoning requests from deterministic Python tool execution.

This improves transparency, debugging, accountability, and understanding of AI-generated changes.

### 7.19 Automatic AI Task Timer

BuildPilot includes a Django management command for automatically selecting tasks that are ready for AI.

The timer selects eligible tasks according to their execution order.

The timer supports:

- Automatic task selection.
- Ordered task execution.
- Manual opt-in activation.
- Single-run execution.
- Continuous execution.
- Error handling.
- Protection against duplicate task claims.
- Workspace and project validation.

**Run the timer continuously:**

```bash
python manage.py run_ai_timer --enable
```

**Execute one timer cycle:**

```bash
python manage.py run_ai_timer --enable --once
```

**Stop continuous execution:**

```text
Ctrl + C
```

Continuous timer execution requires a running worker process. The management command is separate from the Vercel web deployment.

### 7.20 AI Usage and Execution Limits

**Daily project cost limit.** In AI Settings, select a project to set its cumulative estimated USD limit and see the amount used and remaining. Priced Gemini responses, including failed attempts with reported usage, count once on the reporting day in UTC. Earlier priced totals use the run's start day. Costs without usage or pricing data are unavailable. New runs resume after the 00:00 UTC reset.

Workspace AI Settings provides configurable token, estimated USD cost, and tool-call limits.

| Configuration | Purpose |
| --- | --- |
| Maximum Tokens | Controls token usage during an AI run |
| Maximum Estimated Cost | Controls the estimated execution cost |
| Maximum Tool Calls | Controls the number of tool operations |

Each build, rework, and bug-fix run records its limit snapshot, request count, input/output/total tokens, and estimated cost.

Usage is aggregated across provider calls, including bug summaries and retries where usage is returned.

The execution loop checks budgets before further requests or tools and stops safely when a limit is reached.

An in-flight response may cross a configured ceiling; no further tool execution is allowed after a detected limit breach.

Estimates use the configured per-million-token rates and are not billing statements.

Historical runs without usage data display it as unavailable.

### 7.21 In-App Changes Review

The **View Changes** action displays GitHub pull request files, additions, deletions, and available line-level diffs directly inside BuildPilot before task or bug approval.

| Review Information | Description |
| --- | --- |
| Changed Files | Files modified by the AI |
| Additions | Newly added code lines |
| Deletions | Removed code lines |
| Code Differences | Available line-level GitHub patches |
| Pull Request | Associated implementation pull request |

Repository, branch, and workspace validation protect access.

Missing or truncated patches are handled explicitly.

Human approval updates BuildPilot workflow state; merging a GitHub pull request remains a separate action.

### 7.22 Automatic Retry and Attempt Logging

Enable `BUILDPILOT_RETRY_DEMO=true` for staff to use **Demonstrate Retry Exhaustion** on a Ready for AI task. Three simulated HTTP 503 responses exercise the two configured retries with measured waits of about two and four seconds, including the final stop reason in the Run Log.

Transient provider failures are retried up to two times after the initial attempt, with bounded delays and attempt-level Run Log entries.

| Attempt | Description |
| --- | --- |
| Initial Attempt | Original AI provider request |
| Retry 1 | First retry following a transient failure |
| Retry 2 | Second retry following another transient failure |

Permanent errors and exhausted daily quotas are not repeatedly retried.

Retry attempts count toward execution limits, and GitHub write operations remain outside the provider retry boundary to avoid duplicate side effects.

```mermaid
flowchart TD
    A[AI Request] --> B{Request Result}
    B -->|Success| C[Continue Execution]
    B -->|Permanent Failure| D[Record Failure]
    B -->|Transient Failure| E[Wait and Retry]
    E --> F{Retry Result}
    F -->|Success| C
    F -->|Retry Available| E
    F -->|Retry Limit Reached| D
    D --> G[Restore Retryable Workflow State]
```

### 7.23 Project Performance Report

The project report provides a consolidated overview of development progress.

| Metric | Description |
| --- | --- |
| Total Tasks | Number of project development tasks |
| Completed Tasks | Tasks approved by the consultant |
| Tasks Sent Back | Distinct tasks returned for correction |
| Reported Bugs | Number of reported project bugs |
| Resolved Bugs | Number of approved bug fixes |
| Completion Percentage | Percentage of completed tasks |
| Average AI Execution Time | Average recorded AI execution time per completed task |

The average includes recorded build and rework durations for completed tasks and excludes human waiting time and bug-fix durations.

Historical records without timing data are not assigned invented durations.

### 7.24 Project Lesson Usage Tracking

Before an AI request, BuildPilot ranks up to three approved project lessons using shared terms in the run context and lessons, with a fallback for lessons from the same task. Run Logs show the ranking, selection reasons, and confirmed delivery after a usable Gemini response.

Approved bug lessons are stored in the PostgreSQL-backed project skill file and can be exported as `SKILL.md`.

Each tracked lesson includes:

| Field | Description |
| --- | --- |
| Lesson | Reusable project-specific development guidance |
| Originating Bug | Bug from which the lesson was generated |
| Approval Date | Date the lesson was approved |
| Usage Count | Number of later AI runs supplied with the lesson |
| Last Delivery | Latest recorded delivery of the lesson |

Build, rework, and bug-fix runs receive project context.

A lesson is counted once per later run after a usable provider response; retries do not inflate the count.

Run Logs identify the delivered lessons.

The count measures delivery of context, not proof that the model followed every instruction.

### 7.25 Project Navigation

Existing Django templates provide direct navigation between the main project workflow pages.

| Navigation | Purpose |
| --- | --- |
| Brainstorm | Access project brainstorming |
| Requirements | Review requirement documents |
| Technical Plan | Access implementation planning |
| Task Board | Manage development tasks |
| Bug Reports | Review and manage reported bugs |
| Project Skill | Access saved project lessons |
| Run Logs | Inspect AI execution history |
| Project Report | Review project progress |
| AI Settings | Configure execution limits |

**Continue Project** opens the appropriate workflow stage, while **View Task Board** provides direct access when an approved plan and tasks exist.

Report Bug and View Changes actions are available in the relevant workflow screens.

Navigation uses named Django URLs and workspace-scoped context.

---

## 8. Tools Table

BuildPilot separates AI decision-making from deterministic application operations.

### 8.1 Complete Tools and Operations Table

| Tool or Operation | Executed By | Purpose |
| --- | --- | --- |
| Brainstorming | AI | Understand client problems |
| Requirement Generation | AI | Generate structured requirements |
| Requirement Versioning | Python | Preserve requirement history |
| Client Approval | Human | Approve requirement documents |
| Technical Planning | AI | Generate implementation plans |
| Technical Plan Approval | Human | Authorize implementation |
| Task Generation | AI | Divide plans into development tasks |
| Task Selection | Python | Select eligible tasks |
| `list_files` | Python | Retrieve repository file structure |
| `read_file` | Python | Read repository file contents |
| `create_branch` | Python | Create controlled AI branches |
| Code Generation | AI | Generate implementation code |
| `commit_and_push` | Python | Commit and push generated files |
| `open_pull_request` | Python | Create GitHub pull requests |
| Task Status Updates | Python | Maintain workflow state |
| Task Approval | Human | Mark reviewed tasks as Done |
| Send Back | Human | Provide implementation feedback |
| Bug Diagnosis | AI | Analyze reported bugs |
| Bug Fix Generation | AI | Generate implementation corrections |
| Bug Fix Approval | Human | Approve reviewed bug fixes |
| Lesson Generation | AI | Generate project-specific lessons |
| Lesson Storage | Python | Save approved project lessons |
| Project Skill Retrieval | Python | Supply lessons to AI |
| Run Log Recording | Python | Record execution information |
| Token Tracking | Python | Aggregate provider token usage |
| Cost Calculation | Python | Calculate estimated execution cost |
| Execution Limits | Python | Enforce workspace execution budgets |
| Changes Review | Python | Retrieve and display GitHub code differences |
| Automatic Retry | Python | Retry transient provider failures |
| Project Reporting | Python | Calculate project performance metrics |
| Lesson Usage Tracking | Python | Record lesson delivery to later AI runs |
| Workspace Validation | Python | Enforce data isolation |
| Authentication | Django | Authenticate application users |
| Automatic Timer | Python | Execute eligible tasks |

### 8.2 Native AI Function Calling Tools

| Tool Name | Description | Execution |
| --- | --- | --- |
| `list_files` | Retrieves the repository file structure | Python and GitHub API |
| `read_file` | Reads an existing repository file | Python and GitHub API |
| `create_branch` | Creates a controlled AI-specific branch | Python and GitHub API |
| `commit_and_push` | Creates or updates a file and commits the changes | Python and GitHub API |
| `open_pull_request` | Creates a pull request for human review | Python and GitHub API |

AI determines the required tools, while Python validates and executes controlled operations.

Human approval remains mandatory for final task completion and bug resolution.

---

## 9. AI Tool Calling Architecture

BuildPilot uses native function calling through the Gemini API.

```mermaid
sequenceDiagram
    participant H as Consultant
    participant B as BuildPilot
    participant A as Gemini AI
    participant T as Python Tools
    participant G as GitHub

    H->>B: Start AI Task
    B->>A: Task Context and Tool Definitions
    loop AI Tool Execution
        A->>B: Tool Call Request
        B->>T: Validate and Execute Tool
        T->>G: GitHub API Operation
        G-->>T: Operation Result
        T-->>B: Tool Result
        B->>A: Return Tool Result
    end
    A-->>B: Implementation Summary
    B-->>H: Pull Request and Run Log
    H->>B: Approve or Send Back
```

### AI Execution Loop

1. Prepares project and task context.
2. Sends available tool definitions to the AI model.
3. Receives native tool calls.
4. Validates tool arguments.
5. Executes approved Python functions.
6. Returns tool results to the AI.
7. Records execution information.
8. Validates the resulting GitHub operations.
9. Updates the task status.
10. Presents the implementation for human review.

Execution limits prevent uncontrolled tool-calling loops.

---

## 10. Database Design

BuildPilot uses PostgreSQL hosted through Supabase.

Django ORM manages database models, relationships, queries, and migrations.

### 10.1 Database Models

| Model | Purpose |
| --- | --- |
| `User` | Django user authentication |
| `Workspace` | Workspace information |
| `WorkspaceMember` | User and workspace relationship |
| `Client` | Client information |
| `Problem` | Client business problems |
| `BrainstormSession` | Brainstorming sessions |
| `BrainstormMessage` | Consultant and AI messages |
| `RequirementDocument` | Requirement document information |
| `RequirementVersion` | Requirement version history |
| `TechnicalPlan` | Technical implementation plans |
| `Task` | Development tasks and review information |
| `BugReport` | Bug reports and AI fixes |
| `ProjectSkill` | Project-specific lessons |
| `AIRun` | AI execution records |
| `AIRunStep` | Individual execution steps |
| `WorkspaceAISettings` | Workspace execution budgets |
| `LessonUse` | Per-run delivery records for tracked lessons |

### 10.2 Database Relationships

```mermaid
erDiagram
    USER ||--o{ WORKSPACE_MEMBER : belongs_to
    WORKSPACE ||--o{ WORKSPACE_MEMBER : contains
    WORKSPACE ||--o{ CLIENT : manages
    CLIENT ||--o{ PROBLEM : contains
    PROBLEM ||--o{ BRAINSTORM_SESSION : has
    BRAINSTORM_SESSION ||--o{ BRAINSTORM_MESSAGE : contains
    PROBLEM ||--o{ REQUIREMENT_DOCUMENT : has
    REQUIREMENT_DOCUMENT ||--o{ REQUIREMENT_VERSION : contains
    PROBLEM ||--o{ TECHNICAL_PLAN : has
    TECHNICAL_PLAN ||--o{ TASK : contains
    TASK ||--o{ BUG_REPORT : has
    PROBLEM ||--o| PROJECT_SKILL : maintains
    WORKSPACE ||--o{ AI_RUN : records
    AI_RUN ||--o{ AI_RUN_STEP : contains
    WORKSPACE ||--o| WORKSPACE_AI_SETTINGS : configures
    AI_RUN ||--o{ LESSON_USE : records
    BUG_REPORT ||--o{ LESSON_USE : originates
```

Workspace-associated application records maintain workspace references for access control and data isolation.

---

## 11. Project Structure

```text
Buildpilot/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── core/
│   ├── management/
│   │   └── commands/
│   │       └── run_ai_timer.py
│   │
│   ├── migrations/
│   │
│   ├── templates/
│   │   └── core/
│   │       ├── home.html
│   │       ├── login.html
│   │       ├── signup.html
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
│   │       ├── run_log.html
│   │       ├── ai_settings.html
│   │       ├── review_changes.html
│   │       └── project_report.html
│   │
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── ai_service.py
│   ├── ai_tools.py
│   ├── github_service.py
│   ├── execution.py
│   ├── run_log.py
│   ├── skill_service.py
│   ├── tests.py
│   ├── test_ai_errors.py
│   ├── test_run_limits.py
│   ├── test_review_changes.py
│   ├── test_project_report.py
│   └── test_lesson_usage.py
│
├── .env
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

The `.env` file is maintained locally and excluded from GitHub.

Database migrations are included in version control.

---

## 12. Installation and Local Setup

### Prerequisites

- Python 3.11 or compatible Python version.
- Git.
- PostgreSQL database.
- Supabase account.
- Gemini API key.
- GitHub account.
- GitHub personal access token.
- Separate GitHub repository for AI-generated code.

### Step 1: Clone the Repository

```bash
git clone https://github.com/Nikhilkumar3065/Buildpilot.git
cd Buildpilot
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 3: Activate the Virtual Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux or macOS:**

```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file in the project root directory.

```env
DJANGO_SECRET_KEY=your_django_secret_key
DJANGO_DEBUG=True
DJANGO_PRODUCTION=False
DJANGO_SIGNUP_ENABLED=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_CSRF_TRUSTED_ORIGINS=
DJANGO_TRUST_PROXY_SSL_HEADER=False

DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=your_database_host
DB_PORT=5432

GEMINI_API_KEY=your_gemini_api_key
GEMINI_INPUT_USD_PER_MILLION=0.30
GEMINI_OUTPUT_USD_PER_MILLION=2.50

GITHUB_TOKEN=your_github_token
GITHUB_OWNER=your_github_username
GITHUB_REPO=your_demo_repository_name
```

Replace placeholder values with valid credentials.

The token rates shown are configurable estimation examples; use the applicable provider pricing for your deployment.

**Never commit the `.env` file or actual credentials to GitHub.**

### Step 6: Apply Database Migrations

```bash
python manage.py migrate
```

### Step 7: Django Configuration Check

```bash
python manage.py check
```

### Step 8: Start the Application

```bash
python manage.py runserver
```

Open the application in your browser:

http://127.0.0.1:8000

---

## 13. Environment Variables

### 13.1 Django Configuration

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Django application security |
| `DJANGO_DEBUG` | Development debugging configuration |
| `DJANGO_PRODUCTION` | Production security configuration |
| `DJANGO_SIGNUP_ENABLED` | Public registration control |
| `DJANGO_ALLOWED_HOSTS` | Authorized application hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted form submission origins |
| `DJANGO_TRUST_PROXY_SSL_HEADER` | Trusted HTTPS proxy configuration |

### 13.2 PostgreSQL Configuration

| Variable | Purpose |
| --- | --- |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL username |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_HOST` | PostgreSQL hostname |
| `DB_PORT` | PostgreSQL connection port |

### 13.3 Gemini Configuration

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Gemini API authentication |
| `GEMINI_INPUT_USD_PER_MILLION` | Configured input token price in USD per million |
| `GEMINI_OUTPUT_USD_PER_MILLION` | Configured output token price in USD per million |

### 13.4 GitHub Configuration

| Variable | Purpose |
| --- | --- |
| `GITHUB_TOKEN` | GitHub API authentication |
| `GITHUB_OWNER` | Demo repository owner |
| `GITHUB_REPO` | AI-generated output repository |

Sensitive values are loaded from environment variables instead of being hardcoded into the application.

---

## 14. Security Implementation

BuildPilot includes security controls for authentication, database access, AI execution, and GitHub operations.

### 14.1 Authentication Security

- Django password hashing.
- Session-based authentication.
- Login-protected application views.
- CSRF protection.
- Configurable public registration.
- Secure production session cookies.
- Secure production CSRF cookies.

### 14.2 Workspace Security

- Workspace-level ownership validation.
- Workspace-scoped database queries.
- Validation of requested resource IDs.
- Protection against unauthorized cross-workspace access.
- Backend authorization before resource modifications.

### 14.3 GitHub Security

- Environment-based GitHub authentication.
- Repository-specific token permissions.
- Controlled AI branch naming.
- Assigned branch validation.
- File path validation.
- Direct AI writes to main prohibited.
- Human-controlled pull request review and merging.

The configured demonstration repository is shared by the application. Workspace isolation protects BuildPilot records and execution access.

### 14.4 AI Execution Security

- Explicit AI model configuration.
- Workspace execution budgets.
- Tool argument validation.
- Execution limits.
- Controlled GitHub operations.
- Sanitized execution logs.
- Human approval for task completion.
- Human approval for bug resolution.

### 14.5 Production Security

- Django DEBUG disabled in production.
- Explicit allowed hosts.
- Trusted CSRF origins.
- HTTPS redirection.
- Secure cookies.
- Host-level HSTS configuration.
- Environment-based secrets.

### Security Overview

| Security Area | Implementation |
| --- | --- |
| Authentication | Django authentication and secure sessions |
| Data Isolation | Workspace-scoped access validation |
| Database Security | Environment-based database credentials |
| GitHub Security | Controlled branches and repository permissions |
| AI Execution | Validated tools and configurable execution limits |
| Human Control | Mandatory task and bug-fix approval |
| Production Security | HTTPS, secure cookies, and trusted hosts |
| Sensitive Information | Environment variables and sanitized logs |

---

## 15. Demonstration Project: Scope Guard

BuildPilot was demonstrated using a software project called **Scope Guard**.

### 15.1 Business Problem

Software agencies frequently receive additional client requests that were not included in the originally approved project scope.

These requests can create:

- Scope creep.
- Additional development effort.
- Unplanned expenses.
- Delivery delays.
- Disagreements between clients and consultants.

Scope Guard is designed to help consultants identify whether new client requests belong to the approved project scope.

### 15.2 Scope Guard Requirements

The approved requirements include:

- Consultant authentication.
- Client management.
- Project management.
- Included scope management.
- Excluded scope management.
- Project task management.
- Client request recording.
- Rule-based request classification.
- Manual review of ambiguous requests.
- Classification explanations.
- Consultant-controlled classification overrides.

### 15.3 Classification Categories

| Category | Description |
| --- | --- |
| In Scope | Request matches approved project scope |
| Extra Scope | Request matches excluded project scope |
| Needs Manual Review | Request is ambiguous or requires consultant review |

### 15.4 Scope Guard Technology

| Technology | Purpose |
| --- | --- |
| Python | Backend programming |
| Django | Web application framework |
| PostgreSQL | Relational database |
| HTML | Application interface |
| Internal CSS | User interface styling |
| JavaScript | Frontend interactions |
| Rule-Based Classification | Deterministic keyword classification |

The approved implementation uses deterministic classification rather than external AI APIs for classifying client requests.

### 15.5 AI-Generated Development

BuildPilot generated requirements, a technical plan, and development tasks for Scope Guard.

AI implementation runs produced GitHub branches, code commits, and pull requests in the separate demo repository.

Demonstrated development tasks included:

| Task | AI Implementation |
| --- | --- |
| Project Setup | Project dependency configuration |
| Django Initialization | Django project and core application structure |
| Environment Configuration | Application settings and environment configuration |
| Authentication | Login, logout, URLs, and authentication templates |

The Scope Guard repository demonstrates the software development capabilities of BuildPilot through AI-generated implementation artifacts.

### Demo Repository

https://github.com/Nikhilkumar3065/buildpilot-demo-output

---

## 16. Demonstrated AI Execution Results

BuildPilot performed real AI-assisted development operations using AI providers and GitHub.

Demonstrated operations include:

- Native AI function calling.
- Repository file inspection.
- AI branch creation.
- AI-generated code commits.
- GitHub pull request creation.
- Feedback-based implementation corrections.
- Dedicated bug-fix branch creation.
- Project-specific lesson generation.
- Project lesson context supplied to subsequent AI runs.
- Detailed execution log recording.

### 16.1 Example Pull Requests

| Pull Request | Purpose |
| --- | --- |
| [PR #4](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/4) | Project dependency configuration |
| [PR #5](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/5) | Django project initialization and database correction |
| [PR #6](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/6) | Environment-based settings configuration |
| [PR #7](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/7) | Security-related Django settings bug fix |
| [PR #8](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/8) | Authentication implementation |
| [PR #12](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/12) | Gemini fix for incorrect Django context processor imports |

### 16.2 Recorded Gemini Bug-Fix Execution

| Property | Recorded Result |
| --- | --- |
| Run ID | Run #13 |
| Bug ID | Bug #5 |
| Bug Title | Incorrect Django context processor paths |
| AI Model | `gemini-3.5-flash-lite` |
| Execution Type | Bug Fix |
| Execution Status | Succeeded |
| AI Requests | 8 |
| Tool Calls | 6 |
| Total Tokens | 30,693 |
| Estimated Cost | $0.0133703 USD |
| Execution Duration | 24.358 seconds |
| Pull Request | [PR #12](https://github.com/Nikhilkumar3065/buildpilot-demo-output/pull/12) |
| Human Review | Approved |
| Project Lesson | Saved in Project Skill File |

### 16.3 Bug Correction

The AI identified incorrect Django context processor import paths and generated the corresponding correction.

**Incorrect implementation:**

```python
'django.contrib.auth.context_processor.auth',
'django.contrib.messages.context_processor.messages',
```

**Corrected implementation:**

```python
'django.contrib.auth.context_processors.auth',
'django.contrib.messages.context_processors.messages',
```

The fix was approved in BuildPilot and its lesson saved in the project skill file.

Pull requests are available in the demonstration repository:

https://github.com/Nikhilkumar3065/buildpilot-demo-output/pulls

---

## 17. Testing and Validation

BuildPilot includes automated tests for application functionality, workspace security, AI execution behavior, and error handling.

### 17.1 Authentication Tests

- Anonymous user access restrictions.
- Authenticated user access.
- Public registration configuration.
- Existing user access when registration is disabled.

### 17.2 Workspace Isolation Tests

- Cross-workspace client access.
- Cross-workspace problem access.
- Unauthorized requirement access.
- Unauthorized technical plan access.
- Unauthorized task modifications.
- Unauthorized bug report access.
- Unauthorized project skill access.
- Unauthorized execution log access.

### 17.3 AI Workflow Tests

- Task status transitions.
- Human-only task approval.
- Human-only bug resolution.
- GitHub branch restrictions.
- Assigned AI branch validation.
- Review feedback handling.
- Project lesson retrieval.
- AI model configuration consistency.

### 17.4 Timer Tests

- Ordered task selection.
- Eligible task filtering.
- Duplicate execution protection.
- Concurrent task claim protection.
- Provider error handling.
- Task recovery behavior.

### 17.5 AI Error Handling Tests

- API request failures.
- Provider rate limits.
- Non-JSON error responses.
- Invalid tool execution results.
- Execution limit handling.

### 17.6 Execution Controls and Reporting Tests

| Feature | Test Coverage |
| --- | --- |
| Run Limits | Usage aggregation, cost calculation, and safe budget enforcement |
| Changes Review | Workspace authorization, PR validation, and diff rendering |
| Automatic Retry | Transient failures, bounded attempts, and attempt logging |
| Project Report | Completion counts, send-back counts, resolved bugs, and duration calculations |
| Lesson Tracking | Later-run delivery, duplicate prevention, and project isolation |
| Navigation | Six focused tests for project links, workflow access, and review actions |

### 17.7 Test Files

| Test File | Purpose |
| --- | --- |
| `core/tests.py` | Application workflows, workspace security, and navigation |
| `core/test_ai_errors.py` | AI provider failures and retry handling |
| `core/test_run_limits.py` | Token usage, estimated cost, and execution limits |
| `core/test_review_changes.py` | Pull request validation and in-app changes review |
| `core/test_project_report.py` | Project metrics and duration calculations |
| `core/test_lesson_usage.py` | Lesson delivery and usage tracking |

### 17.8 Test Results

| Validation | Result |
| --- | --- |
| Automated Tests | 89 Passed |
| Test Database | Isolated Local PostgreSQL |
| External HTTP Requests | Blocked During Tests |

The latest reported automated test run passed all 89 tests using isolated local PostgreSQL with external HTTP blocked.

Tests do not consume Gemini generation quota or modify live GitHub repositories.

### 17.9 Running Tests

Use an isolated local PostgreSQL database for tests rather than production Supabase credentials.

**Run the complete test suite:**

```bash
python manage.py test
```

**Run AI error tests:**

```bash
python manage.py test core.test_ai_errors
```

**Run execution limit tests:**

```bash
python manage.py test core.test_run_limits
```

**Run changes review tests:**

```bash
python manage.py test core.test_review_changes
```

**Run project report tests:**

```bash
python manage.py test core.test_project_report
```

**Run lesson usage tests:**

```bash
python manage.py test core.test_lesson_usage
```

**Run Django system checks:**

```bash
python manage.py check
```

**Check migration consistency:**

```bash
python manage.py makemigrations --check --dry-run
```

**Check applied migrations:**

```bash
python manage.py migrate --check
```

Automated PostgreSQL test runs and targeted regression tests were used during development.

---

## 18. Error Handling

BuildPilot includes error handling for external API communication, GitHub operations, and AI execution.

### Handled Scenarios

| Error Scenario | Handling |
| --- | --- |
| Missing API Credentials | Configuration error reporting |
| Invalid AI Responses | Response validation |
| AI Provider Rate Limits | Rate-limit handling and bounded retries where appropriate |
| Provider Availability Errors | Controlled error handling |
| Invalid Tool Arguments | Tool argument validation |
| GitHub API Errors | Error recording and controlled execution |
| Unauthorized Branch Operations | Branch validation and operation rejection |
| Maximum Tool-Call Limits | Safe execution stopping |
| Invalid Workflow Transitions | Workflow state validation |
| Missing Human Review Feedback | Feedback validation |
| Unauthorized Workspace Access | Workspace permission enforcement |

When a handled AI execution error occurs, BuildPilot records the failure and restores the appropriate retryable workflow state.

Execution logs help consultants understand the cause of failures.

External provider availability and serverless execution duration remain operational characteristics of the hosting services.

---

## 19. What Broke and How I Fixed It

### Issue 1: AI Model Availability

**Problem:**

Earlier provider availability and quota restrictions motivated a direct Gemini integration.

**Solution:**

BuildPilot now uses `gemini-3.5-flash-lite` with native function calling, explicit model identification, and structured provider error handling.

### Issue 2: AI Tool-Call Limits

**Problem:**

Early AI execution attempts reached the maximum tool-call limit before completing implementation.

**Solution:**

- Improved the AI execution loop.
- Refined tool definitions.
- Added repository inspection tools.
- Improved execution validation.
- Maintained controlled execution limits.

### Issue 3: Incorrect Database Technology

**Problem:**

An AI-generated Django implementation initially used SQLite, which did not match the approved PostgreSQL requirement.

**Solution:**

- Sent the task back with consultant feedback.
- AI updated the existing branch and pull request.
- PostgreSQL configuration replaced SQLite.
- Environment variables were used for database configuration.

### Issue 4: Insecure Generated Django Settings

**Problem:**

AI-generated settings included development-oriented security values.

**Solution:**

- Created a bug report.
- Used AI-assisted bug diagnosis.
- Generated a dedicated bug-fix branch.
- Created a pull request containing the correction.
- Generated a project-specific security lesson.

### Issue 5: AI Provider Rate Limits

**Problem:**

The free AI provider returned HTTP 429 rate-limit responses.

**Solution:**

- Added explicit rate-limit handling.
- Handled non-JSON provider error responses.
- Recorded execution failures.
- Restored retryable task status after handled failures.
- Added bounded retries for transient provider failures.

### Issue 6: Requirements File Encoding

**Problem:**

Vercel initially failed to parse `requirements.txt` because Windows PowerShell had saved the file using UTF-16 encoding.

**Solution:**

- Identified the UTF-16 byte-order mark.
- Converted `requirements.txt` to UTF-8.
- Preserved dependency versions.
- Committed the corrected file.
- Successfully deployed the Django application.

### Issue 7: Vercel Bad Request (400)

**Problem:**

The deployed application initially returned HTTP 400 because Django rejected the production hostname.

**Solution:**

- Inspected Vercel runtime logs.
- Identified Django's `DisallowedHost` exception.
- Configured production environment variables.
- Added an explicit production hostname fallback.
- Redeployed the application.

**Production Domain:**

https://buildpilot-umhf.vercel.app

### Issue 8: Production Configuration

**Problem:**

Local development settings required additional production controls.

**Solution:**

- Disabled Django debugging in production.
- Configured trusted hosts and CSRF origins.
- Added secure cookie settings.
- Configured HTTPS security.
- Added configurable registration.
- Managed sensitive credentials through Vercel environment variables.

---

## 20. Production Deployment

BuildPilot is deployed on Vercel using Django and Supabase PostgreSQL.

### Live Application

https://buildpilot-umhf.vercel.app

### 20.1 Deployment Configuration

| Property | Configuration |
| --- | --- |
| Hosting Platform | Vercel |
| Framework | Django |
| Source Repository | Buildpilot |
| Deployment Branch | `main` |
| Root Directory | `./` |
| Database | Supabase PostgreSQL |
| Environment | Production |
| Protocol | HTTPS |
| Dependency File | `requirements.txt` |
| AI Model | `gemini-3.5-flash-lite` |

### 20.2 Production Environment Configuration

```env
DJANGO_PRODUCTION=True
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=buildpilot-umhf.vercel.app
DJANGO_CSRF_TRUSTED_ORIGINS=https://buildpilot-umhf.vercel.app
```

Public registration is controlled using:

```env
DJANGO_SIGNUP_ENABLED=True
```

Set this variable to `False` when restricted demonstration access is required.

The HTTPS proxy setting is configurable according to the trusted hosting environment.

Database credentials, Django secret keys, GitHub tokens, and Gemini API keys are managed securely through Vercel Environment Variables.

### 20.3 Deployment Process

1. Push application code to GitHub.
2. Import the repository into Vercel.
3. Select the Django framework.
4. Configure production environment variables.
5. Deploy the application.
6. Access the production domain.

GitHub integration supports deployment of subsequent application updates.

The main production domain is the supported application URL.

```mermaid
flowchart LR
    A[Local Development] --> B[GitHub Repository]
    B --> C[Vercel Deployment]
    C --> D[Live BuildPilot Application]
    D --> E[Supabase PostgreSQL]
    D --> F[Gemini API]
    D --> G[GitHub REST API]
```

---

## 21. Running the Application

### 21.1 Local Application

```bash
python manage.py runserver
```

Open:

http://127.0.0.1:8000

### 21.2 Live Application

https://buildpilot-umhf.vercel.app

### 21.3 Automatic AI Timer

```bash
python manage.py run_ai_timer --enable
```

### 21.4 Single Timer Execution

```bash
python manage.py run_ai_timer --enable --once
```

### 21.5 Django Administration

Create an administrator account:

```bash
python manage.py createsuperuser
```

Access the local Django administration interface:

http://127.0.0.1:8000/admin/

### Command Reference

| Command | Purpose |
| --- | --- |
| `python manage.py runserver` | Start the local application |
| `python manage.py migrate` | Apply database migrations |
| `python manage.py check` | Run Django system checks |
| `python manage.py test` | Execute automated tests |
| `python manage.py createsuperuser` | Create an administrator account |
| `python manage.py run_ai_timer --enable` | Start continuous AI task execution |
| `python manage.py run_ai_timer --enable --once` | Execute a single timer cycle |

---

## 22. Key Design Principles

### Human-in-the-Loop Development

AI assists with software implementation, but humans maintain control over approvals and final decisions.

### Separation of AI and Code

AI handles reasoning, planning, and code generation.

Deterministic Python functions handle validated operations, database updates, permissions, and GitHub communication.

### Incremental Development

Large software projects are divided into smaller tasks that can be implemented and reviewed independently.

### Persistent Project Learning

Approved project lessons are stored and supplied during future AI executions.

### Execution Transparency

Run Logs provide visibility into AI requests, tool execution, results, timing, and errors.

### Secure Development

Authentication, workspace isolation, controlled GitHub access, and environment-based credentials protect application operations.

### Cost Control

The application uses an explicitly configured Gemini model, token and estimated cost budgets, bounded retries, and tool-call limits.

---

## 23. Project Implementation Summary

| Module | Implementation |
| --- | --- |
| User Authentication | Implemented |
| Workspace Management | Implemented |
| Workspace Data Isolation | Implemented |
| Client Management | Implemented |
| Client Problem Management | Implemented |
| AI Brainstorming | Implemented |
| Requirement Generation | Implemented |
| Requirement Versioning | Implemented |
| Client Approval | Implemented |
| Technical Plan Generation | Implemented |
| Technical Plan Approval | Implemented |
| Automatic Task Generation | Implemented |
| Kanban Task Board | Implemented |
| Native AI Tool Calling | Implemented |
| GitHub Integration | Implemented |
| AI Branch Creation | Implemented |
| AI Code Generation | Implemented |
| GitHub Commits | Implemented |
| Pull Request Creation | Implemented |
| Human Task Approval | Implemented |
| Send Back and Rework | Implemented |
| Bug Reporting | Implemented |
| AI Bug Fixing | Implemented |
| Human Bug Review | Implemented |
| Project Skill | Implemented |
| Project Lesson Reuse | Implemented |
| AI Run Logs | Implemented |
| Automatic Task Timer | Implemented |
| AI Error Handling | Implemented |
| PostgreSQL Integration | Implemented |
| Automated Tests | Implemented |
| Responsive User Interface | Implemented |
| Production Configuration | Implemented |
| GitHub Repository | Published |
| Vercel Deployment | Configured |
| Project Documentation | Completed |
| Gemini Native Tool Calling | Implemented |
| Token and Cost Tracking | Implemented |
| Workspace Run Limits | Implemented |
| In-App Changes Review | Implemented |
| Automatic Retry | Implemented |
| Project Performance Report | Implemented |
| Lesson Usage Tracking | Implemented |
| Project Navigation | Implemented |

---

## 24. Learning Outcomes

Developing BuildPilot provided practical experience in:

- Django application development.
- PostgreSQL database design.
- Cloud database integration.
- REST API communication.
- AI model integration.
- Native AI function calling.
- AI agent execution workflows.
- GitHub API integration.
- Automated code generation.
- Human-in-the-loop development.
- Multi-workspace application architecture.
- Requirement version control.
- Bug management.
- Persistent AI project context.
- Execution logging.
- Automated testing.
- Application security.
- Error handling.
- Cloud deployment.
- Git version control.

---

## 25. Conclusion

BuildPilot demonstrates how consultants and artificial intelligence can collaborate throughout the software development lifecycle.

The application transforms client problems into structured requirements, technical plans, development tasks, AI-generated code, and GitHub pull requests.

Human review ensures that consultants remain responsible for important implementation decisions, while project skills and execution logs provide persistent context and transparency.

BuildPilot combines AI-assisted software development, deterministic tool execution, human supervision, secure workspace management, and cloud deployment into a single collaborative platform.

---

## 26. Developer

**Nikhil Kumar**

Computer Science and Engineering

Artificial Intelligence and Machine Learning

| Resource | Link |
| --- | --- |
| GitHub Profile | [Nikhilkumar3065](https://github.com/Nikhilkumar3065) |
| Project Repository | [BuildPilot](https://github.com/Nikhilkumar3065/Buildpilot) |
| Live Application | [BuildPilot Live](https://buildpilot-umhf.vercel.app) |
| Demo Output Repository | [AI-Generated Demo](https://github.com/Nikhilkumar3065/buildpilot-demo-output) |

---

**BuildPilot — A Collaborative Software Development Platform for Consultants and AI**
