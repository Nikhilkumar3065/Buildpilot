from urllib.parse import urlsplit
import os
import base64
import re
import requests
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_OWNER = os.getenv("GITHUB_OWNER")
GITHUB_REPO = os.getenv("GITHUB_REPO")

GITHUB_API_URL = "https://api.github.com"
PR_FILE_PAGE_LIMIT = 5
PR_FILES_PER_PAGE = 100
PR_PATCH_CHAR_LIMIT = 10_000
PR_TOTAL_PATCH_CHAR_LIMIT = 250_000


def pull_request_number(url):
    if not GITHUB_OWNER or not GITHUB_REPO or not isinstance(url, str):
        raise ValueError("A pull request in the configured GitHub repository is required.")
    parsed = urlsplit(url)
    parts = parsed.path.strip("/").split("/")
    if (
        parsed.scheme != "https" or parsed.netloc != "github.com"
        or parsed.query or parsed.fragment or len(parts) != 4
        or parts[0].lower() != GITHUB_OWNER.lower()
        or parts[1].lower() != GITHUB_REPO.lower()
        or parts[2] != "pull" or not parts[3].isascii() or not parts[3].isdigit()
    ):
        raise ValueError("A pull request in the configured GitHub repository is required.")
    return int(parts[3])


def get_github_headers():
    if not GITHUB_TOKEN:
        raise ValueError("GitHub token is missing.")

    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def validate_ai_branch(branch_name):
    if not isinstance(branch_name, str):
        raise ValueError("Branch name must be text.")

    if not branch_name.startswith("ai/"):
        raise ValueError(
            "AI operations are allowed only on ai/ branches."
        )

    validate_git_branch(branch_name)


def validate_git_branch(branch_name):
    if (
        not isinstance(branch_name, str)
        or not branch_name
        or len(branch_name) > 240
        or branch_name.endswith("/")
        or branch_name.endswith(".")
        or "//" in branch_name
        or ".." in branch_name
        or "@{" in branch_name
        or branch_name == "@"
        or any(char in " ~^:?*[\\" or ord(char) < 32 or ord(char) == 127 for char in branch_name)
        or any(not part or part.startswith(".") or part.endswith(".lock") for part in branch_name.split("/"))
    ):
        raise ValueError("Invalid branch name.")


def validate_file_path(file_path):
    if not isinstance(file_path, str) or not file_path:
        raise ValueError("Invalid file path.")
    if file_path.startswith("/") or "\\" in file_path or any(
        part in ("", ".", "..") for part in file_path.split("/")
    ):
        raise ValueError("Invalid file path.")


class PullRequestChangesError(RuntimeError):
    """A safe error message for the human review page."""


def _read_pr_json(url, headers, params=None):
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10, allow_redirects=False)
    except requests.Timeout:
        raise PullRequestChangesError("GitHub took too long to return the pull request changes.") from None
    except requests.RequestException:
        raise PullRequestChangesError("BuildPilot could not connect to GitHub. Please try again.") from None

    status = response.status_code
    if status == 429 or (
        status == 403 and (
            response.headers.get("X-RateLimit-Remaining") == "0" or response.headers.get("Retry-After")
        )
    ):
        raise PullRequestChangesError("GitHub is rate limiting requests. Please try again later.")
    if status in (401, 403):
        raise PullRequestChangesError("GitHub did not authorize access to this pull request.")
    if status in (404, 410):
        raise PullRequestChangesError("This pull request is unavailable in GitHub.")
    if status != 200:
        raise PullRequestChangesError("GitHub could not return changes for this pull request.")

    try:
        return response.json(), "next" in response.links
    except ValueError:
        raise PullRequestChangesError("GitHub returned an unreadable pull request response.") from None


def get_pull_request_changes(url, branch, *, allowed_bases=("main",)):
    if not url:
        raise PullRequestChangesError("No pull request has been saved for this item.")
    try:
        number = pull_request_number(url)
        if number < 1:
            raise ValueError
    except ValueError:
        raise PullRequestChangesError("The saved pull request URL is invalid or uses a different repository.") from None
    try:
        validate_ai_branch(branch)
    except ValueError:
        raise PullRequestChangesError("This item has no valid assigned AI branch.") from None
    try:
        headers = get_github_headers()
    except ValueError:
        raise PullRequestChangesError("GitHub authentication is not configured.") from None

    repository = f"{GITHUB_OWNER}/{GITHUB_REPO}"
    repo_path = f"{quote(GITHUB_OWNER, safe='')}/{quote(GITHUB_REPO, safe='')}"
    endpoint = f"{GITHUB_API_URL}/repos/{repo_path}/pulls/{number}"
    metadata, _ = _read_pr_json(endpoint, headers)
    if not isinstance(metadata, dict) or type(metadata.get("number")) is not int or metadata["number"] != number:
        raise PullRequestChangesError("GitHub did not return the expected pull request.")
    head, base = metadata.get("head"), metadata.get("base")
    for ref in (head, base):
        repo = ref.get("repo") if isinstance(ref, dict) else None
        name = repo.get("full_name") if isinstance(repo, dict) else None
        if not isinstance(name, str) or name.casefold() != repository.casefold():
            raise PullRequestChangesError("The pull request does not belong to the configured repository.")
    if head.get("ref") != branch or base.get("ref") not in allowed_bases or base.get("ref") == branch:
        raise PullRequestChangesError("The pull request branches do not match this review item.")

    files = []
    patch_budget = PR_TOTAL_PATCH_CHAR_LIMIT
    oversized_page = False
    for page in range(1, PR_FILE_PAGE_LIMIT + 1):
        batch, more = _read_pr_json(
            f"{endpoint}/files", headers, {"per_page": PR_FILES_PER_PAGE, "page": page},
        )
        if not isinstance(batch, list) or any(
            not isinstance(entry, dict) or not isinstance(entry.get("filename"), str)
            for entry in batch
        ):
            raise PullRequestChangesError("GitHub returned an unreadable changed-file list.")
        oversized_page |= len(batch) > PR_FILES_PER_PAGE
        for entry in batch[:PR_FILES_PER_PAGE]:
            file = {key: entry.get(key) for key in ("filename", "status", "previous_filename")}
            for key in ("additions", "deletions", "changes"):
                count = entry.get(key)
                file[key] = count if type(count) is int and count >= 0 else 0
            patch = entry.get("patch")
            if isinstance(patch, str) and patch:
                preview_size = min(PR_PATCH_CHAR_LIMIT, patch_budget)
                preview = patch[:preview_size]
                lines = preview.splitlines()
                file["patch_truncated"] = (
                    len(preview) < len(patch)
                    or sum(line.startswith("+") for line in lines) < file["additions"]
                    or sum(line.startswith("-") for line in lines) < file["deletions"]
                )
                patch_budget -= len(preview)
                file["patch"] = preview
            files.append(file)
        if not more:
            break

    reported_files = metadata.get("changed_files")
    truncated = more or oversized_page or (type(reported_files) is int and reported_files > len(files))
    body = metadata.get("body")
    structured = re.match(
        r"\A## Summary\n([^\n]{1,600})\n\n\*\*Risk level:\*\* (low|medium|high)\n",
        body if isinstance(body, str) else "",
    )
    return {
        "number": number, "branch": branch, "base": base["ref"],
        "url": f"https://github.com/{repo_path}/pull/{number}",
        "files": files, "file_count": reported_files if type(reported_files) is int else len(files),
        "additions": sum(file["additions"] for file in files),
        "deletions": sum(file["deletions"] for file in files),
        "truncated": truncated,
        "summary": structured[1] if structured else "",
        "risk": structured[2] if structured else "",
        "head_sha": head.get("sha"),
        "merged": metadata.get("merged") is True,
    }


def bug_ci_status(changes):
    sha = changes.get("head_sha")
    if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{40}", sha):
        return "Current pull request head is unavailable."
    root = f"{GITHUB_API_URL}/repos/{GITHUB_OWNER}/{GITHUB_REPO}/actions"
    try:
        headers = get_github_headers()
        runs, _ = _read_pr_json(
            f"{root}/workflows/buildpilot-regression.yml/runs", headers,
            {"head_sha": sha, "event": "pull_request", "per_page": 20},
        )
        workflow_run = next(
            (run for run in runs.get("workflow_runs", [])
             if run.get("head_sha") == sha and run.get("event") == "pull_request"
             and (run.get("head_branch") == changes["branch"])
             and type(run.get("id")) is int and type(run.get("run_attempt")) is int),
            None,
        )
        if not workflow_run:
            return "No regression workflow result for the current head."
        if workflow_run.get("status") != "completed":
            return "Regression workflow pending for the current head."
        if workflow_run.get("conclusion") != "success":
            return "Regression workflow completed without a passing result for the current head."
        jobs, _ = _read_pr_json(
            f"{root}/runs/{workflow_run['id']}/attempts/{workflow_run['run_attempt']}/jobs", headers,
        )
    except (PullRequestChangesError, ValueError, AttributeError, TypeError):
        return "GitHub regression test results are unavailable."
    if not isinstance(jobs, dict) or not isinstance(jobs.get("jobs"), list):
        return "GitHub regression test results are unavailable."
    for job in jobs["jobs"]:
        if job.get("name") == "Regression tests" and job.get("conclusion") == "success":
            if any(step.get("name") == "Run regression tests" and step.get("conclusion") == "success"
                   for step in job.get("steps", [])):
                return "Passed"
    return "The regression test step did not pass for the current head."


# ==========================================
# GET REPOSITORY INFORMATION
# ==========================================

def changed_regression_tests(files):
    """Find Django/Python test modules with executable additions in a PR diff."""
    test_statement = re.compile(r"\b(?:def\s+test_\w+|assert\s|self\.assert\w+\s*\(|pytest\.raises\s*\()")
    tests = []
    for file in files:
        name = file["filename"]
        module = name.rsplit("/", 1)[-1]
        if file["status"] not in {"added", "modified"} or not module.endswith(".py"):
            continue
        if module != "tests.py" and not module.startswith(("test_", "tests_")) and not module.endswith("_test.py"):
            continue
        for hunk in re.split(r"^@@.*@@.*$", file.get("patch") or "", flags=re.MULTILINE):
            additions = [line[1:].strip() for line in hunk.splitlines() if line.startswith("+")]
            additions = [line for line in additions if line and not line.startswith(("#", '"', "'"))]
            context = [line[1:].strip() for line in hunk.splitlines() if line.startswith(" ")]
            if additions and any(
                test_statement.search(line) for line in [*additions, *context]
                if not line.startswith(("#", '"', "'"))
            ):
                tests.append(name)
                break
    return tests


def get_repository_info():
    if not GITHUB_OWNER or not GITHUB_REPO:
        raise ValueError(
            "GitHub repository configuration is missing."
        )

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}"
    )

    response = requests.get(
        url,
        headers=get_github_headers(),
        timeout=30,
    )

    if not response.ok:
        raise Exception(
            f"GitHub API Error {response.status_code}: "
            f"{response.text}"
        )

    return response.json()


# ==========================================
# LIST REPOSITORY FILES
# ==========================================

def list_files(branch="main", directory="", *, base_branch="main"):

    if not GITHUB_OWNER or not GITHUB_REPO:
        raise ValueError(
            "GitHub repository configuration is missing."
        )

    if branch == base_branch:
        validate_git_branch(branch)
    else:
        validate_ai_branch(branch)

    if not isinstance(directory, str):
        raise ValueError("Directory must be text.")

    if directory:
        validate_file_path(directory)

    headers = get_github_headers()

    encoded_branch = quote(branch, safe="")

    # Retrieve the Git tree for the selected branch.

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/"
        f"git/trees/{encoded_branch}"
    )

    response = requests.get(
        url,
        headers=headers,
        params={"recursive": "1"},
        timeout=30,
    )

    if response.status_code == 404:
        raise FileNotFoundError(
            f"Branch or repository tree not found: {branch}"
        )

    if not response.ok:
        raise RuntimeError(
            f"GitHub file listing failed: "
            f"HTTP {response.status_code}"
        )

    data = response.json()

    tree = data.get("tree", [])

    files = []
    directories = []

    directory_prefix = (
        f"{directory}/" if directory else ""
    )

    directory_exists = not directory

    for item in tree:

        path = item.get("path", "")
        item_type = item.get("type", "")

        if not path:
            continue

        if path == directory and item_type == "tree":
            directory_exists = True

        # Return only files inside the requested directory.

        if directory_prefix:
            if not path.startswith(directory_prefix):
                continue

            directory_exists = True

        if item_type == "blob":
            files.append(path)

        elif item_type == "tree":
            directories.append(path)

    github_truncated = bool(
        data.get("truncated", False)
    )

    if not directory_exists and not github_truncated:
        raise FileNotFoundError(
            f"Directory not found: {directory}"
        )

    files.sort()
    directories.sort()

    # Limit output size to avoid excessive AI token usage.

    max_files = 500
    max_directories = 200

    total_files = len(files)
    total_directories = len(directories)

    output_truncated = (
        total_files > max_files
        or total_directories > max_directories
    )

    return {
        "branch": branch,
        "directory": directory or "/",
        "total_files": total_files,
        "total_directories": total_directories,
        "files": files[:max_files],
        "directories": directories[:max_directories],
        "truncated": (
            github_truncated or output_truncated
        ),
    }


# ==========================================
# READ REPOSITORY FILE
# ==========================================

def read_file(file_path, branch="main", *, base_branch="main"):

    validate_file_path(file_path)

    if branch == base_branch:
        validate_git_branch(branch)
    else:
        validate_ai_branch(branch)

    encoded_path = quote(file_path, safe="/")

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/"
        f"contents/{encoded_path}"
    )

    response = requests.get(
        url,
        headers=get_github_headers(),
        params={"ref": branch},
        timeout=30,
    )

    if response.status_code == 404:
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if not response.ok:
        raise Exception(
            f"GitHub API Error {response.status_code}: "
            f"{response.text}"
        )

    data = response.json()

    if data.get("type") != "file":
        raise ValueError(
            "The requested path is not a file."
        )

    content = base64.b64decode(
        data["content"]
    ).decode("utf-8")

    return content


# ==========================================
# CREATE AI BRANCH
# ==========================================

def create_branch(branch_name, base_branch="main"):

    validate_ai_branch(branch_name)

    validate_git_branch(base_branch)

    if branch_name == base_branch:
        raise ValueError(
            "New branch and base branch must be different."
        )

    headers = get_github_headers()

    encoded_base = quote(base_branch, safe="/")

    base_url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/"
        f"git/ref/heads/{encoded_base}"
    )

    base_response = requests.get(
        base_url,
        headers=headers,
        timeout=30,
    )

    if not base_response.ok:
        raise Exception(
            f"Could not read base branch {base_branch}: "
            f"{base_response.status_code}: "
            f"{base_response.text}"
        )

    base_sha = base_response.json()["object"]["sha"]

    create_url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/git/refs"
    )

    response = requests.post(
        create_url,
        headers=headers,
        json={
            "ref": f"refs/heads/{branch_name}",
            "sha": base_sha,
        },
        timeout=30,
    )

    if not response.ok:
        raise Exception(
            f"Branch creation failed: "
            f"{response.status_code}: {response.text}"
        )

    return response.json()


# ==========================================
# COMMIT AND PUSH FILE
# ==========================================

def commit_and_push(
    file_path,
    content,
    branch_name,
    commit_message
):

    validate_ai_branch(branch_name)
    validate_file_path(file_path)
    if file_path.casefold().startswith(".github/workflows/"):
        raise ValueError("AI commits cannot change GitHub Actions workflows.")

    if not isinstance(content, str):
        raise ValueError("File content must be text.")

    if not commit_message or not commit_message.strip():
        raise ValueError("Commit message is required.")

    headers = get_github_headers()

    encoded_path = quote(file_path, safe="/")

    file_url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/"
        f"contents/{encoded_path}"
    )

    existing_response = requests.get(
        file_url,
        headers=headers,
        params={"ref": branch_name},
        timeout=30,
    )

    file_sha = None

    if existing_response.status_code == 200:

        existing_data = existing_response.json()

        if existing_data.get("type") != "file":
            raise ValueError(
                "The requested path is not a file."
            )

        file_sha = existing_data["sha"]

    elif existing_response.status_code != 404:

        raise Exception(
            f"Could not check existing file: "
            f"{existing_response.status_code}: "
            f"{existing_response.text}"
        )

    encoded_content = base64.b64encode(
        content.encode("utf-8")
    ).decode("utf-8")

    payload = {
        "message": commit_message,
        "content": encoded_content,
        "branch": branch_name,
    }

    if file_sha:
        payload["sha"] = file_sha

    response = requests.put(
        file_url,
        headers=headers,
        json=payload,
        timeout=30,
    )

    if not response.ok:
        raise Exception(
            f"Commit and push failed: "
            f"{response.status_code}: {response.text}"
        )

    return response.json()


# ==========================================
# OPEN PULL REQUEST
# ==========================================

def review_body(summary, risk, details=""):
    if not isinstance(summary, str) or not 0 < len(summary.strip()) <= 600 or len(summary.strip().splitlines()) != 1:
        raise ValueError("A plain-English pull request summary of 1 to 600 characters is required.")
    if not isinstance(risk, str) or risk not in ("low", "medium", "high"):
        raise ValueError("Pull request risk must be low, medium, or high.")
    if not isinstance(details, str):
        raise ValueError("Pull request details must be text.")
    return f"## Summary\n{summary.strip()}\n\n**Risk level:** {risk}\n\n{details}"


def update_pull_request_summary(url, branch, *, summary, risk):
    body = review_body(summary, risk)
    number = pull_request_number(url)
    validate_ai_branch(branch)
    endpoint = f"{GITHUB_API_URL}/repos/{GITHUB_OWNER}/{GITHUB_REPO}/pulls/{number}"
    headers = get_github_headers()
    pr, _ = _read_pr_json(endpoint, headers)
    if (
        pr.get("state") != "open" or pr.get("number") != number
        or (pr.get("head") or {}).get("ref") != branch
        or (pr.get("base") or {}).get("ref") != "main"
        or ((pr.get("head") or {}).get("repo") or {}).get("full_name", "").casefold()
        != f"{GITHUB_OWNER}/{GITHUB_REPO}".casefold()
    ):
        raise PullRequestChangesError("The existing open pull request does not match this task.")
    try:
        response = requests.patch(endpoint, headers=headers, json={"body": body}, timeout=10, allow_redirects=False)
    except requests.RequestException:
        raise PullRequestChangesError("BuildPilot could not update the pull request summary.") from None
    if response.status_code != 200:
        raise PullRequestChangesError("GitHub could not update the pull request summary.")
    return (pr.get("head") or {}).get("sha")


def open_pull_request(
    branch_name,
    title,
    body,
    base_branch="main",
    *,
    summary,
    risk,
):

    validate_ai_branch(branch_name)

    validate_git_branch(base_branch)

    if branch_name == base_branch:
        raise ValueError(
            "Pull request head and base must be different."
        )

    if not title or not title.strip():
        raise ValueError(
            "Pull request title is required."
        )

    body = review_body(summary, risk, body)
    headers = get_github_headers()

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/pulls"
    )

    payload = {
        "title": title,
        "body": body,
        "head": branch_name,
        "base": base_branch,
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=30,
    )

    if not response.ok:
        raise Exception(
            f"Pull request creation failed: "
            f"{response.status_code}: {response.text}"
        )

    return response.json()
