BuildPilot
A Collaborative Software Development Platform for Consultants and AI
BuildPilot is an AI-powered software development platform where consultants and artificial intelligence work together to transform client problems into structured requirements, technical plans, development tasks, and GitHub pull requests.

The platform combines AI-assisted development with human supervision, workspace isolation, automated GitHub operations, bug fixing, project-specific learning, and execution transparency.
1. Project Links
Resource	Link
Live Application	https://buildpilot-umhf.vercel.app
GitHub Repository	https://github.com/Nikhilkumar3065/Buildpilot.git
AI Generated Demo Repository	https://github.com/Nikhilkumar3065/buildpilot-demo-output
AI Provider	Google AI Studio
Database Provider	https://supabase.com
Deployment Platform	https://vercel.com


2. Project Objective
Traditional software development requires consultants and developers to manually understand client problems, prepare requirements, design technical solutions, implement features, and review code.

BuildPilot simplifies this process by providing a collaborative environment where AI assists with software development while consultants maintain control over important decisions.

The main objectives are:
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
3. Technology Stack
Technology	Purpose
Python	Backend programming
Django	Web application framework
PostgreSQL	Relational database
Supabase	Cloud PostgreSQL hosting
HTML5	Frontend structure
CSS3	Responsive user interface
JavaScript	Frontend interactions
Gemini API	AI model integration
Gemini 3.5 Flash Lite	AI reasoning and tool calling
GitHub REST API	Repository operations
Python Requests	External API communication
Python Dotenv	Environment variable management
Markdown	Technical documentation rendering
Bleach	HTML sanitization
Vercel	Cloud deployment
Git	Version control


The application uses PostgreSQL as its database without an SQLite fallback.
4. AI Model
BuildPilot integrates directly with Google's Gemini API using its OpenAI-compatible Chat Completions endpoint.
Property	Details
Model	Gemini 3.5 Flash Lite
Exact model ID	gemini-3.5-flash-lite
Provider	Google Gemini
Authentication	GEMINI_API_KEY
Tool calling	Native function calling
API endpoint	https://generativelanguage.googleapis.com/v1beta/openai/chat/completions


The same model supports brainstorming, requirements, technical planning, task generation, implementation, rework, bug diagnosis and lesson generation. BuildPilot preserves tool-call identifiers and provider-specific assistant metadata, including thought signatures, across multi-step tool interactions. The model can be accessed using Gemini's free tier, subject to provider quotas. Estimated costs are calculated separately from actual provider billing.
5. System Architecture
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
6. Complete Application Workflow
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
    M --> N{Review Decision} N -->|Approve| O[Done]
    N -->|Send Back| P[Review Feedback]
    P --> K O --> Q[Bug Reporting]
    Q --> R[AI Bug Fix]
    R --> S[Human Bug Review]
    S --> T[Project Skill Update]
    T --> K
```
7. Core Features
7.1 User Authentication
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
7.2 Workspace Management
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
7.3 Client Management
Consultants can create and manage client information.

Client records contain:
- Client name.
- Client email.
- Associated workspace.
- Creation timestamp.
Client information is stored in PostgreSQL.
7.4 Client Problem Management
Consultants can record business problems received from clients.

Each problem is associated with a client and workspace.

The problem description becomes the starting point for the AI-assisted software development workflow.
7.5 AI Brainstorming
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
7.6 Requirements Generation
BuildPilot converts brainstorming conversations into structured requirement documents.

Each requirement document contains six sections:
1. Problem Statement
2. Users
3. Must Do
4. Must Not Do
5. Success Criteria
6. Open Questions
Requirements are written in understandable language so consultants and clients can review them.
7.7 Requirement Version Control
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
7.8 Technical Plan Generation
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
7.9 Automatic Task Generation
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
7.10 Kanban Task Board
BuildPilot provides a visual task board with six workflow statuses.
Status	Description
Backlog	Task is available for future development
Ready for AI	Task is approved for AI execution
AI Building	AI implementation is in progress
Needs Human Check	AI implementation is available for review
Done	Task has been approved by a human
Sent Back	Task requires corrections based on feedback


The task board supports task organization, AI execution, human review, and feedback-based rework.
7.11 AI Task Execution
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
7.12 GitHub Integration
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

Repository:

https://github.com/Nikhilkumar3065/buildpilot-demo-output

AI task branches follow a controlled naming convention.

AI operations are restricted to assigned AI branches.

Direct AI writes to the main branch are prohibited.
7.13 Human Review
BuildPilot follows a human-in-the-loop development approach.

After successful AI implementation, the task moves to:
Needs Human Check

The consultant can review:
- AI implementation summary.
- Generated or modified files.
- GitHub branch.
- Pull request.
- Execution logs.
The consultant can then:
- Approve the task.
- Send the task back with feedback.
Only a human can mark a task as Done.

Task approval inside BuildPilot and pull request merging inside GitHub are separate human-controlled operations.
7.14 Feedback-Based Rework
If the generated implementation does not satisfy the approved requirements, the consultant can send the task back.

Review comments are stored in the database.

During rework, AI receives the review feedback and updates the existing task branch and pull request.

This allows implementation corrections without unnecessarily creating a new pull request for the same task.
7.15 Bug Reporting
Consultants can report bugs against development tasks.

A bug report contains:
- Bug title.
- Steps to reproduce.
- Expected behavior.
- Actual behavior.
- Associated task.
- Current bug status.
- AI diagnosis.
- Human review feedback.
Bug reports are maintained separately from development tasks.
7.16 AI Bug Fixing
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
AI cannot independently mark a bug as resolved.
7.17 Project Skill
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
7.18 AI Run Logs
BuildPilot records AI execution activity through detailed run logs.

Each execution can contain:
- AI model information.
- Execution type.
- Start time.
- Completion time.
- Execution duration.
- Tool names.
- Sanitized tool inputs.
- Tool execution results.
- Execution status.
- AI-generated summaries.
- GitHub branch.
- Pull request URL.
- Error information.
- Project lesson context.
The Run Log distinguishes AI reasoning requests from deterministic Python tool execution.

This improves transparency, debugging, accountability, and understanding of AI-generated changes.
7.19 Automatic AI Task Timer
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
Run the timer continuously:
python manage.py run_ai_timer --enable
Execute one timer cycle:
python manage.py run_ai_timer --enable --once
Stop continuous execution using:
Ctrl + C

Continuous timer execution requires a running worker process. The management command is separate from the Vercel web deployment.
7.20 AI Usage and Execution Limits
Workspace AI Settings provides configurable token, estimated USD cost and tool-call limits. Each build, rework and bug-fix run records its limit snapshot, request count, input/output/total tokens and estimated cost. Usage is aggregated across provider calls, including bug summaries and retries where usage is returned. The execution loop checks budgets before further requests or tools and stops safely when a limit is reached. An in-flight response may cross a configured ceiling; no further tool execution is allowed after a detected limit breach. Estimates use the configured per-million-token rates and are not billing statements. Historical runs without usage data display it as unavailable.
7.21 In-App Changes Review
The View Changes action displays GitHub pull request files, additions, deletions and available line-level diffs directly inside BuildPilot before task or bug approval. Repository, branch and workspace validation protect access. Missing or truncated patches are handled explicitly. Human approval updates BuildPilot workflow state; merging a GitHub pull request remains a separate action.
7.22 Automatic Retry and Attempt Logging
Transient provider failures are retried up to two times after the initial attempt, with bounded delays and attempt-level Run Log entries. Permanent errors and exhausted daily quotas are not repeatedly retried. Retry attempts count toward execution limits, and GitHub write operations remain outside the provider retry boundary to avoid duplicate side effects.
7.23 Project Performance Report
The project report displays total tasks, completed tasks, distinct tasks sent back, reported and resolved bugs, completion percentage and average AI execution time per completed task. The average includes recorded build and rework durations for completed tasks and excludes human waiting time and bug-fix durations. Historical records without timing data are not assigned invented durations.
7.24 Project Lesson Usage Tracking
Approved bug lessons are stored in the PostgreSQL-backed project skill file and can be exported as SKILL.md. Each tracked lesson includes its originating bug, approval date, count of later runs supplied with the lesson and last delivery information. Build, rework and bug-fix runs receive project context. A lesson is counted once per later run after a usable provider response; retries do not inflate the count. Run Logs identify the delivered lessons. The count measures delivery of context, not proof that the model followed every instruction.
7.25 Project Navigation
Existing Django templates provide direct navigation between Brainstorm, Requirements, Technical Plan, Task Board, Bug Reports, Project Skill, Run Logs, Project Report and AI Settings. Continue Project opens the appropriate workflow stage, while View Task Board provides direct access when an approved plan and tasks exist. Report Bug and View Changes actions are available in the relevant workflow screens. Navigation uses named Django URLs and workspace-scoped context.
8. Tools Table
BuildPilot separates AI decision-making from deterministic application operations.
Tool or Operation	Executed By	Purpose
Brainstorming	AI	Understand client problems
Requirement Generation	AI	Generate structured requirements
Requirement Versioning	Python	Preserve requirement history
Client Approval	Human	Approve requirement documents
Technical Planning	AI	Generate implementation plans
Technical Plan Approval	Human	Authorize implementation
Task Generation	AI	Divide plans into development tasks
Task Selection	Python	Select eligible tasks
list_files	Python	Retrieve repository file structure
read_file	Python	Read repository file contents
create_branch	Python	Create controlled AI branches
Code Generation	AI	Generate implementation code
commit_and_push	Python	Commit and push generated files
open_pull_request	Python	Create GitHub pull requests
Task Status Updates	Python	Maintain workflow state
Task Approval	Human	Mark reviewed tasks as Done
Send Back	Human	Provide implementation feedback
Bug Diagnosis	AI	Analyze reported bugs
Bug Fix Generation	AI	Generate implementation corrections
Lesson Generation	AI	Generate project-specific lessons
Lesson Storage	Python	Save approved project lessons
Project Skill Retrieval	Python	Supply lessons to AI
Run Log Recording	Python	Record execution information
Workspace Validation	Python	Enforce data isolation
Authentication	Django	Authenticate application users
Automatic Timer	Python	Execute eligible tasks


AI determines the required tools, while Python validates and executes controlled operations.

Human approval remains mandatory for final task completion and bug resolution.
9. AI Tool Calling Architecture
BuildPilot uses native function calling through the Gemini API.
```mermaid
sequenceDiagram
    participant H as Consultant
    participant B as BuildPilot
    participant A as AI Model
    participant T as Python Tools
    participant G as GitHub
H->>B: Start AI Task
B->>A: Task Context and Tool Definitions
A->>B: Tool Call Request
B->>T: Validate and Execute Tool
T->>G: GitHub API Operation
G-->>T: Operation Result
T-->>B: Tool Result
B->>A: Return Tool Result
A-->>B: Implementation Summary
B-->>H: Pull Request and Run Log
H->>B: Approve or Send Back

```
The AI execution loop:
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
10. Database Design
BuildPilot uses PostgreSQL hosted through Supabase.

Django ORM manages database models, relationships, queries, and migrations.
Database Models
Model	Purpose
User	Django user authentication
Workspace	Workspace information
WorkspaceMember	User and workspace relationship
Client	Client information
Problem	Client business problems
BrainstormSession	Brainstorming sessions
BrainstormMessage	Consultant and AI messages
RequirementDocument	Requirement document information
RequirementVersion	Requirement version history
TechnicalPlan	Technical implementation plans
Task	Development tasks and review information
BugReport	Bug reports and AI fixes
ProjectSkill	Project-specific lessons
AIRun	AI execution records
AIRunStep	Individual execution steps
WorkspaceAISettings	Workspace execution budgets
LessonUse	Per-run delivery records for tracked lessons


Database Relationships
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
11. Project Structure
Buildpilot/
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── core/
│   ├── management/commands/run_ai_timer.py
│   ├── migrations/
│   ├── templates/core/
│   │   ├── home.html
│   │   ├── login.html
│   │   ├── signup.html
│   │   ├── clients.html
│   │   ├── problems.html
│   │   ├── brainstorm.html
│   │   ├── requirements.html
│   │   ├── technical_plan.html
│   │   ├── task_board.html
│   │   ├── report_bug.html
│   │   ├── bug_reports.html
│   │   ├── bug_detail.html
│   │   ├── project_skill.html
│   │   ├── run_log.html
│   │   ├── ai_settings.html
│   │   ├── review_changes.html
│   │   └── project_report.html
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
├── .env (local only)
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
The .env file is maintained locally and excluded from GitHub.

Database migrations are included in version control.
12. Installation and Local Setup
Prerequisites
- Python 3.11 or compatible Python version.
- Git.
- PostgreSQL database.
- Supabase account.
- Gemini API key.
- GitHub account.
- GitHub personal access token.
- Separate GitHub repository for AI-generated code.
Step 1: Clone the Repository
git clone https://github.com/Nikhilkumar3065/Buildpilot.git
cd Buildpilot
Step 2: Create a Virtual Environment
python -m venv venv
Step 3: Activate the Virtual Environment
Windows PowerShell:
.\venv\Scripts\Activate.ps1
Linux or macOS:
source venv/bin/activate
Step 4: Install Dependencies
pip install -r requirements.txt
Step 5: Configure Environment Variables
Create a .env file in the project root directory.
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
Replace placeholder values with valid credentials. The token rates shown are configurable estimation examples; use the applicable provider pricing for your deployment.

Never commit the .env file or actual credentials to GitHub.
Step 6: Apply Database Migrations
python manage.py migrate
Step 7: Django Configuration Check
python manage.py check
Step 8: Start the Application
python manage.py runserver
Open:
http://127.0.0.1:8000

13. Environment Variables
Variable	Purpose
DJANGO_SECRET_KEY	Django application security
DJANGO_DEBUG	Development debugging configuration
DJANGO_PRODUCTION	Production security configuration
DJANGO_SIGNUP_ENABLED	Public registration control
DJANGO_ALLOWED_HOSTS	Authorized application hostnames
DJANGO_CSRF_TRUSTED_ORIGINS	Trusted form submission origins
DJANGO_TRUST_PROXY_SSL_HEADER	Trusted HTTPS proxy configuration
DB_NAME	PostgreSQL database name
DB_USER	PostgreSQL username
DB_PASSWORD	PostgreSQL password
DB_HOST	PostgreSQL hostname
DB_PORT	PostgreSQL connection port
GEMINI_API_KEY	Gemini API authentication
GEMINI_INPUT_USD_PER_MILLION	Configured input token price in USD per million
GEMINI_OUTPUT_USD_PER_MILLION	Configured output token price in USD per million
GITHUB_TOKEN	GitHub API authentication
GITHUB_OWNER	Demo repository owner
GITHUB_REPO	AI-generated output repository


Sensitive values are loaded from environment variables instead of being hardcoded into the application.
14. Security Implementation
BuildPilot includes security controls for authentication, database access, AI execution, and GitHub operations.
Authentication Security
- Django password hashing.
- Session-based authentication.
- Login-protected application views.
- CSRF protection.
- Configurable public registration.
- Secure production session cookies.
- Secure production CSRF cookies.
Workspace Security
- Workspace-level ownership validation.
- Workspace-scoped database queries.
- Validation of requested resource IDs.
- Protection against unauthorized cross-workspace access.
- Backend authorization before resource modifications.
GitHub Security
- Environment-based GitHub authentication.
- Repository-specific token permissions.
- Controlled AI branch naming.
- Assigned branch validation.
- File path validation.
- Direct AI writes to main prohibited.
- Human-controlled pull request review and merging.
The configured demonstration repository is shared by the application. Workspace isolation protects BuildPilot records and execution access.
AI Execution Security
- Explicit AI model configuration.
- Explicit model configuration and workspace execution budgets.
- Tool argument validation.
- Execution limits.
- Controlled GitHub operations.
- Sanitized execution logs.
- Human approval for task completion.
- Human approval for bug resolution.
Production Security
- Django DEBUG disabled in production.
- Explicit allowed hosts.
- Trusted CSRF origins.
- HTTPS redirection.
- Secure cookies.
- Host-level HSTS configuration.
- Environment-based secrets.
15. Demonstration Project: Scope Guard
BuildPilot was demonstrated using a software project called Scope Guard.
Business Problem
Software agencies frequently receive additional client requests that were not included in the originally approved project scope.

These requests can create:
- Scope creep.
- Additional development effort.
- Unplanned expenses.
- Delivery delays.
- Disagreements between clients and consultants.
Scope Guard is designed to help consultants identify whether new client requests belong to the approved project scope.
Scope Guard Requirements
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
Classification Categories
Category	Description
In Scope	Request matches approved project scope
Extra Scope	Request matches excluded project scope
Needs Manual Review	Request is ambiguous or requires consultant review


Scope Guard Technology
- Python.
- Django.
- PostgreSQL.
- HTML.
- Internal CSS.
- JavaScript.
- Rule-based keyword classification.
The approved implementation uses deterministic classification rather than external AI APIs for classifying client requests.
AI-Generated Development
BuildPilot generated requirements, a technical plan, and development tasks for Scope Guard.

AI implementation runs produced GitHub branches, code commits, and pull requests in the separate demo repository.

Demonstrated development tasks included:
Task	AI Implementation
Project Setup	Project dependency configuration
Django Initialization	Django project and core application structure
Environment Configuration	Application settings and environment configuration
Authentication	Login, logout, URLs, and authentication templates


The Scope Guard repository demonstrates the software development capabilities of BuildPilot through AI-generated implementation artifacts.
Demo Repository
https://github.com/Nikhilkumar3065/buildpilot-demo-output
16. Demonstrated AI Execution Results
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
Example Pull Requests
Pull Request	Purpose
PR #4	Project dependency configuration
PR #5	Django project initialization and database correction
PR #6	Environment-based settings configuration
PR #7	Security-related Django settings bug fix
PR #8	Authentication implementation
PR #12	Gemini fix for incorrect Django context processor imports


Recorded Gemini execution: Run #13 successfully fixed Bug #5 using gemini-3.5-flash-lite: 8 AI requests, 6 tool calls, 30,693 total tokens, $0.0133703 estimated cost and 24.358 seconds of execution. The fix was approved in BuildPilot and its lesson saved in the project skill file.

Pull requests are available in the demonstration repository:

https://github.com/Nikhilkumar3065/buildpilot-demo-output/pulls
17. Testing and Validation
BuildPilot includes automated tests for application functionality, workspace security, AI execution behavior, and error handling.
Authentication Tests
- Anonymous user access restrictions.
- Authenticated user access.
- Public registration configuration.
- Existing user access when registration is disabled.
Workspace Isolation Tests
- Cross-workspace client access.
- Cross-workspace problem access.
- Unauthorized requirement access.
- Unauthorized technical plan access.
- Unauthorized task modifications.
- Unauthorized bug report access.
- Unauthorized project skill access.
- Unauthorized execution log access.
AI Workflow Tests
- Task status transitions.
- Human-only task approval.
- Human-only bug resolution.
- GitHub branch restrictions.
- Assigned AI branch validation.
- Review feedback handling.
- Project lesson retrieval.
- AI model configuration consistency.
Timer Tests
- Ordered task selection.
- Eligible task filtering.
- Duplicate execution protection.
- Concurrent task claim protection.
- Provider error handling.
- Task recovery behavior.
AI Error Handling Tests
- API request failures.
- Provider rate limits.
- Non-JSON error responses.
- Invalid tool execution results.
- Execution limit handling.
Execution Controls and Reporting Tests
- Run limits: usage aggregation, cost calculation and safe budget enforcement.
- Changes review: workspace authorization, PR validation and diff rendering.
- Automatic retry: transient failures, bounded attempts and attempt logging.
- Project report: completion counts, send-back counts, resolved bugs and duration calculations.
- Lesson tracking: later-run delivery, duplicate prevention and project isolation.
- Navigation: six focused tests for project links, workflow access and review actions.
The latest reported automated test run passed all 89 tests using isolated local PostgreSQL with external HTTP blocked. Tests do not consume Gemini generation quota or modify live GitHub repositories.
Run Tests
Use an isolated local PostgreSQL database for tests rather than production Supabase credentials.
python manage.py test
Run AI error tests:
python manage.py test core.test_ai_errors
Run Django system checks:
python manage.py check
Check migration consistency:
python manage.py makemigrations --check --dry-run
Check applied migrations:
python manage.py migrate --check
Automated PostgreSQL test runs and targeted regression tests were used during development.
18. Error Handling
BuildPilot includes error handling for external API communication, GitHub operations, and AI execution.

Handled scenarios include:
- Missing API credentials.
- Invalid AI responses.
- AI provider rate limits.
- AI provider availability errors.
- Invalid tool arguments.
- GitHub API errors.
- Unauthorized branch operations.
- Maximum tool-call limits.
- Invalid workflow transitions.
- Missing human review feedback.
- Unauthorized workspace access.
When a handled AI execution error occurs, BuildPilot records the failure and restores the appropriate retryable workflow state.

Execution logs help consultants understand the cause of failures.

External provider availability and serverless execution duration remain operational characteristics of the hosting services.
19. What Broke and How I Fixed It
Issue 1: AI Model Availability
Earlier provider availability and quota restrictions motivated a direct Gemini integration. BuildPilot now uses gemini-3.5-flash-lite with native function calling, explicit model identification and structured provider error handling.
Issue 2: AI Tool-Call Limits
Early AI execution attempts reached the maximum tool-call limit before completing implementation.

Solution:
- Improved the AI execution loop.
- Refined tool definitions.
- Added repository inspection tools.
- Improved execution validation.
- Maintained controlled execution limits.
Issue 3: Incorrect Database Technology
An AI-generated Django implementation initially used SQLite, which did not match the approved PostgreSQL requirement.

Solution:
- Sent the task back with consultant feedback.
- AI updated the existing branch and pull request.
- PostgreSQL configuration replaced SQLite.
- Environment variables were used for database configuration.
Issue 4: Insecure Generated Django Settings
AI-generated settings included development-oriented security values.

Solution:
- Created a bug report.
- Used AI-assisted bug diagnosis.
- Generated a dedicated bug-fix branch.
- Created a pull request containing the correction.
- Generated a project-specific security lesson.
Issue 5: AI Provider Rate Limits
The free AI provider returned HTTP 429 rate-limit responses.

Solution:
- Added explicit rate-limit handling.
- Handled non-JSON provider error responses.
- Recorded execution failures.
- Restored retryable task status after handled failures.
- Added bounded retries for transient provider failures.
Issue 6: Requirements File Encoding
Vercel initially failed to parse requirements.txt because Windows PowerShell had saved the file using UTF-16 encoding.

Solution:
- Identified the UTF-16 byte-order mark.
- Converted requirements.txt to UTF-8.
- Preserved dependency versions.
- Committed the corrected file.
- Successfully deployed the Django application.
Issue 7: Vercel Bad Request (400)
The deployed application initially returned HTTP 400 because Django rejected the production hostname.

Solution:
- Inspected Vercel runtime logs.
- Identified Django's DisallowedHost exception.
- Configured production environment variables.
- Added an explicit production hostname fallback.
- Redeployed the application.
Production domain:

https://buildpilot-umhf.vercel.app
Issue 8: Production Configuration
Local development settings required additional production controls.

Solution:
- Disabled Django debugging in production.
- Configured trusted hosts and CSRF origins.
- Added secure cookie settings.
- Configured HTTPS security.
- Added configurable registration.
- Managed sensitive credentials through Vercel environment variables.
20. Production Deployment
BuildPilot is deployed on Vercel using Django and Supabase PostgreSQL.
Live Application
https://buildpilot-umhf.vercel.app
Deployment Configuration
Property	Configuration
Hosting Platform	Vercel
Framework	Django
Source Repository	Buildpilot
Deployment Branch	main
Root Directory	./
Database	Supabase PostgreSQL
Environment	Production
Protocol	HTTPS
Dependency File	requirements.txt


Production Environment Configuration
DJANGO_PRODUCTION=True
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=buildpilot-umhf.vercel.app
DJANGO_CSRF_TRUSTED_ORIGINS=https://buildpilot-umhf.vercel.app
Public registration is controlled using:
DJANGO_SIGNUP_ENABLED=True
Set this variable to False when restricted demonstration access is required.

The HTTPS proxy setting is configurable according to the trusted hosting environment.

Database credentials, Django secret keys, GitHub tokens, and Gemini API keys are managed securely through Vercel Environment Variables.
Deployment Process
1. Push application code to GitHub.
2. Import the repository into Vercel.
3. Select the Django framework.
4. Configure production environment variables.
5. Deploy the application.
6. Access the production domain.
GitHub integration supports deployment of subsequent application updates.

The main production domain is the supported application URL.
21. Running the Application
Local Application
python manage.py runserver
http://127.0.0.1:8000

Live Application
https://buildpilot-umhf.vercel.app
Automatic AI Timer
python manage.py run_ai_timer --enable
Single Timer Execution
python manage.py run_ai_timer --enable --once
Django Administration
Create an administrator account:

python manage.py createsuperuser

Access the local Django administration interface:

http://127.0.0.1:8000/admin/
22. Key Design Principles
Human-in-the-Loop Development
AI assists with software implementation, but humans maintain control over approvals and final decisions.
Separation of AI and Code
AI handles reasoning, planning, and code generation.

Deterministic Python functions handle validated operations, database updates, permissions, and GitHub communication.
Incremental Development
Large software projects are divided into smaller tasks that can be implemented and reviewed independently.
Persistent Project Learning
Approved project lessons are stored and supplied during future AI executions.
Execution Transparency
Run Logs provide visibility into AI requests, tool execution, results, timing, and errors.
Secure Development
Authentication, workspace isolation, controlled GitHub access, and environment-based credentials protect application operations.
Cost Control
The application uses an explicitly configured Gemini model, token and estimated cost budgets, bounded retries, and tool-call limits.
23. Project Implementation Summary
Module	Implementation
User Authentication	Implemented
Workspace Management	Implemented
Workspace Data Isolation	Implemented
Client Management	Implemented
Client Problem Management	Implemented
AI Brainstorming	Implemented
Requirement Generation	Implemented
Requirement Versioning	Implemented
Client Approval	Implemented
Technical Plan Generation	Implemented
Technical Plan Approval	Implemented
Automatic Task Generation	Implemented
Kanban Task Board	Implemented
Native AI Tool Calling	Implemented
GitHub Integration	Implemented
AI Branch Creation	Implemented
AI Code Generation	Implemented
GitHub Commits	Implemented
Pull Request Creation	Implemented
Human Task Approval	Implemented
Send Back and Rework	Implemented
Bug Reporting	Implemented
AI Bug Fixing	Implemented
Human Bug Review	Implemented
Project Skill	Implemented
Project Lesson Reuse	Implemented
AI Run Logs	Implemented
Automatic Task Timer	Implemented
AI Error Handling	Implemented
PostgreSQL Integration	Implemented
Automated Tests	Implemented
Responsive User Interface	Implemented
Production Configuration	Implemented
GitHub Repository	Published
Vercel Deployment	Configured
Project Documentation	Completed
Gemini Native Tool Calling	Implemented
Token and Cost Tracking	Implemented
Workspace Run Limits	Implemented
In-App Changes Review	Implemented
Automatic Retry	Implemented
Project Performance Report	Implemented
Lesson Usage Tracking	Implemented
Project Navigation	Implemented


24. Learning Outcomes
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
25. Conclusion
BuildPilot demonstrates how consultants and artificial intelligence can collaborate throughout the software development lifecycle.

The application transforms client problems into structured requirements, technical plans, development tasks, AI-generated code, and GitHub pull requests.

Human review ensures that consultants remain responsible for important implementation decisions, while project skills and execution logs provide persistent context and transparency.

BuildPilot combines AI-assisted software development, deterministic tool execution, human supervision, secure workspace management, and cloud deployment into a single collaborative platform.
26. Developer
Nikhil Kumar

Computer Science and Engineering
Artificial Intelligence and Machine Learning

GitHub:

https://github.com/Nikhilkumar3065

Project Repository:

https://github.com/Nikhilkumar3065/Buildpilot.git

Live Application:

https://buildpilot-umhf.vercel.app