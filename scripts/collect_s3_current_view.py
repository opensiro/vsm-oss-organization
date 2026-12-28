#!/usr/bin/env python3
"""Read-only source inventory of the four in-scope OpenSiro S1 domains.

This is an S3 *support* view, not S3 authority, active S1 admission, an S3
current-control decision, a transaction, or evidence for a VSM grade.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import sys
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

REPOSITORIES = (
    "opensiro/vsm-harness-index",
    "opensiro/vsm-harness-skills",
    "opensiro/awesome-vsm-harness",
    "opensiro/upstream",
)
API = "https://api.github.com"
ISSUE_LIMIT = 100
MAX_PAGES = 20
RUN_LIMIT = 100
MAX_RUN_PAGES = 3
JOB_LIMIT = 100
# Explicitly show a missing expected schedule, even if it has no recent run.
SCHEDULES = {
    "opensiro/vsm-harness-index": ("discovery-queue-dedupe.yml", "github-stars.yml"),
    "opensiro/vsm-harness-skills": ("validate.yml",),
    "opensiro/awesome-vsm-harness": ("index-consistency.yml",),
    "opensiro/upstream": ("refresh-activity.yml", "observe-issues.yml"),
}
BOUNDARY = "CANDIDATES_ONLY_NOT_ACTIVE_S1_OR_S3_EVIDENCE"


class CurrentViewError(RuntimeError):
    pass


def github_get(path: str) -> object:
    if not path.startswith("/repos/opensiro/") or ".." in path:
        raise CurrentViewError("refusing unsupported GitHub API route")
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "opensiro-s3-current-view-readonly",
    }
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    request = Request(API + path, headers=headers)
    try:
        with urlopen(request, timeout=30) as response:  # noqa: S310 - fixed GitHub API
            return json.load(response)
    except (HTTPError, URLError, ValueError, TimeoutError) as exc:
        raise CurrentViewError(f"source read failed: {path}: {type(exc).__name__}") from exc


def required_text(obj: dict, key: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise CurrentViewError(f"missing source value: {key}")
    return value


def open_items(fetch: Callable[[str], object], repo: str, kind: str) -> list[dict]:
    """Read all pages; do not silently turn a partial inventory into a whole view."""
    result: list[dict] = []
    for page in range(1, MAX_PAGES + 1):
        path = (f"/repos/{repo}/{kind}?state=open&per_page={ISSUE_LIMIT}"
                f"&sort=updated&direction=desc&page={page}")
        items = fetch(path)
        if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
            raise CurrentViewError(f"{repo}: unavailable or malformed {kind} page {page}")
        result.extend(items)
        if len(items) < ISSUE_LIMIT:
            return result
    raise CurrentViewError(f"{repo}: exceeded pagination limit for {kind}")


def scheduled_record(run: dict, repo: str, branch: str, main_sha: str) -> dict:
    if (not isinstance(run, dict) or run.get("event") != "schedule" or run.get("head_branch") != branch
            or any(type(run.get(k)) is not int or run[k] < 1 for k in ("id", "workflow_id", "run_attempt"))
            or run.get("html_url") != f"https://github.com/{repo}/actions/runs/{run['id']}"):
        raise CurrentViewError(f"{repo}: unexpected scheduled run identity")
    path = required_text(run, "path")
    head = required_text(run, "head_sha")
    if (not re.fullmatch(r"\.github/workflows/[\w. -]+\.ya?ml", path)
            or not re.fullmatch(r"[a-f0-9]{40}", head)):
        raise CurrentViewError(f"{repo}: invalid scheduled workflow path or revision")
    try:
        datetime.strptime(required_text(run, "created_at"), "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise CurrentViewError(f"{repo}: invalid scheduled run timestamp") from exc
    status = required_text(run, "status")
    if status == "completed":
        required_text(run, "conclusion")
    elif status not in {"queued", "in_progress", "waiting", "pending", "requested"}:
        raise CurrentViewError(f"{repo}: unknown scheduled run status")
    elif run.get("conclusion") is not None:
        raise CurrentViewError(f"{repo}: incomplete run has a conclusion")
    return {**{k: run.get(k) for k in ("id", "workflow_id", "run_attempt", "html_url",
                                       "created_at", "status", "conclusion", "head_sha")},
            "head_matches_observed_main": head == main_sha}


def summarize_runs(records: list[dict], expected: bool) -> dict:
    records = sorted(records, key=lambda r: (r["created_at"], r["id"]), reverse=True)
    latest = records[0] if records else None
    # A recreated workflow may reuse an old path. Never join these histories.
    completed = [r for r in records if r["status"] == "completed"
                 and r["workflow_id"] == latest["workflow_id"]]
    failures = 0
    for run in completed:
        if run["conclusion"] != "failure":
            break
        failures += 1
    return {"expected": expected, "latest": latest,
            "last_completed": completed[0] if completed else None,
            "consecutive_failures_in_sample": failures if completed else None}


def failure_details(fetch: Callable[[str], object], repo: str, branch: str, run: dict) -> dict:
    """Inspect one immutable run attempt without reading logs or inferring causes."""
    attempt = run["run_attempt"]
    path = (f"/repos/{repo}/actions/runs/{run['id']}/attempts/{attempt}/jobs"
            f"?per_page={JOB_LIMIT}&page=1")
    response = fetch(path)
    if (not isinstance(response, dict) or type(response.get("total_count")) is not int
            or not isinstance(response.get("jobs"), list)
            or len(response["jobs"]) != response["total_count"] or response["total_count"] > JOB_LIMIT):
        raise CurrentViewError(f"{repo}: incomplete or oversized job inventory for {run['html_url']}")
    seen = set()
    failed = []
    for job in response["jobs"]:
        if (not isinstance(job, dict)
                or any(type(job.get(k)) is not int or job[k] < 1 for k in ("id", "run_id", "run_attempt"))
                or job["id"] in seen or job["run_id"] != run["id"] or job["run_attempt"] != attempt
                or job.get("html_url") != f"{run['html_url']}/job/{job['id']}"
                or job.get("head_branch") != branch or job.get("head_sha") != run["head_sha"]
                or job.get("status") != "completed"):
            raise CurrentViewError(f"{repo}: job outside observed scheduled attempt")
        seen.add(job["id"])
        if required_text(job, "conclusion") != "failure":
            continue
        if not isinstance(job.get("steps"), list):
            raise CurrentViewError(f"{repo}: failed job steps unavailable")
        numbers = set()
        steps = []
        for step in job["steps"]:
            if (not isinstance(step, dict) or type(step.get("number")) is not int
                    or step["number"] < 1 or step["number"] in numbers or step.get("status") != "completed"):
                raise CurrentViewError(f"{repo}: invalid failed job step")
            numbers.add(step["number"])
            if required_text(step, "conclusion") == "failure":
                steps.append({"number": step["number"], "name": required_text(step, "name")})
        failed.append({"id": job["id"], "name": required_text(job, "name"),
                       "html_url": job["html_url"], "failed_steps": steps})
    return {"run_id": run["id"], "run_attempt": attempt, "jobs_checked": len(seen), "failed_jobs": failed}


def scheduled_runs(fetch: Callable[[str], object], repo: str, branch: str, main_sha: str, *,
                   include_failed_jobs: bool = False) -> dict:
    """A bounded sample of scheduled executions only. Never infer that output was delivered."""
    expected = {".github/workflows/" + filename for filename in SCHEDULES[repo]}
    grouped = {name: [] for name in expected}
    seen = set()
    total = None
    for page in range(1, MAX_RUN_PAGES + 1):
        path = (f"/repos/{repo}/actions/runs?event=schedule&branch={branch}"
                f"&per_page={RUN_LIMIT}&page={page}")
        response = fetch(path)
        if (not isinstance(response, dict) or type(response.get("total_count")) is not int
                or response["total_count"] < 0 or not isinstance(response.get("workflow_runs"), list)):
            raise CurrentViewError(f"{repo}: scheduled run inventory unavailable")
        count, runs = response["total_count"], response["workflow_runs"]
        if (total is not None and count != total) or len(runs) != min(RUN_LIMIT, count - len(seen)):
            raise CurrentViewError(f"{repo}: partial or moving scheduled run inventory")
        total = count
        for run in runs:
            record = scheduled_record(run, repo, branch, main_sha)
            if record["id"] in seen:
                raise CurrentViewError(f"{repo}: duplicate scheduled run")
            seen.add(record["id"])
            grouped.setdefault(run["path"], []).append(record)
        workflows = {name: summarize_runs(records, name in expected)
                     for name, records in sorted(grouped.items())}
        if len(seen) == total or all(workflows[name]["last_completed"] for name in expected):
            break
    if include_failed_jobs:
        for workflow in workflows.values():
            run = workflow["last_completed"]
            if workflow["expected"] and run and run["conclusion"] == "failure":
                workflow["failure_details"] = failure_details(fetch, repo, branch, run)
    return {"sampled_runs": len(seen), "history_truncated": len(seen) < total,
            "workflows": workflows}


def collect(fetch: Callable[[str], object] = github_get, *, observed_at: str | None = None,
            include_scheduled_runs: bool = False, include_failed_jobs: bool = False) -> dict:
    observed_at = observed_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    output: dict = {
        "observed_at_utc": observed_at,
        "system_in_focus": "OpenSiro VSM Harness OSS: Index/Skills/Awesome/Upstream S1",
        "classification": BOUNDARY,
        "s3_admission": "NOT_ASSESSED",
        "warning": "Open issues/PRs are candidate sources, never proof of executing S1 work, shared constraint, G1 authority or S3 function.",
        "domains": [],
    }
    for repo in REPOSITORIES:
        details = fetch(f"/repos/{repo}")
        if not isinstance(details, dict):
            raise CurrentViewError(f"{repo}: repo metadata unavailable")
        branch = required_text(details, "default_branch")
        # GitHub names are path components. Reject unexpected characters.
        if not branch.replace("-", "").replace("_", "").replace(".", "").isalnum():
            raise CurrentViewError(f"{repo}: unexpected default-branch ref")
        b = fetch(f"/repos/{repo}/branches/{branch}")
        if not isinstance(b, dict) or not isinstance(b.get("commit"), dict):
            raise CurrentViewError(f"{repo}: branch response unavailable")
        sha = required_text(b["commit"], "sha")
        if len(sha) != 40 or any(ch not in "0123456789abcdef" for ch in sha.lower()):
            raise CurrentViewError(f"{repo}: invalid default-branch commit")
        issues = open_items(fetch, repo, "issues")
        pulls = open_items(fetch, repo, "pulls")
        open_issues = []
        for issue in issues:
            if not isinstance(issue, dict):
                raise CurrentViewError(f"{repo}: malformed issue")
            if issue.get("pull_request"):
                continue
            open_issues.append({
                "number": issue["number"],
                "title": required_text(issue, "title"),
                "url": required_text(issue, "html_url"),
                "updated_at": required_text(issue, "updated_at"),
                "work_admitted": "UNKNOWN",
            })
        open_pulls = []
        for pr in pulls:
            if not isinstance(pr, dict) or not isinstance(pr.get("head"), dict):
                raise CurrentViewError(f"{repo}: malformed pull request")
            open_pulls.append({
                "number": pr["number"],
                "title": required_text(pr, "title"),
                "url": required_text(pr, "html_url"),
                "head_sha": required_text(pr["head"], "sha"),
                "draft": pr.get("draft") is True,
                "work_admitted": "UNKNOWN",
            })
        domain = {
            "repo": repo,
            "source_main": f"https://github.com/{repo}/tree/{sha}",
            "main_sha": sha,
            "open_issues": open_issues,
            "open_pulls": open_pulls,
        }
        if include_scheduled_runs or include_failed_jobs:
            domain["scheduled_runs"] = scheduled_runs(fetch, repo, branch, sha,
                                                       include_failed_jobs=include_failed_jobs)
            current = fetch(f"/repos/{repo}/branches/{branch}")
            if (not isinstance(current, dict) or not isinstance(current.get("commit"), dict)
                    or current["commit"].get("sha") != sha):
                raise CurrentViewError(f"{repo}: default branch unavailable or moved during observation")
        output["domains"].append(domain)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="local JSON path; stdout otherwise")
    parser.add_argument("--include-scheduled-runs", action="store_true",
                        help="include a bounded sample of scheduled GitHub Actions runs per domain")
    parser.add_argument("--include-failed-jobs", action="store_true",
                        help="include scheduled runs and inspect each expected workflow if its last completed run failed")
    args = parser.parse_args(argv)
    try:
        report = collect(include_scheduled_runs=args.include_scheduled_runs,
                         include_failed_jobs=args.include_failed_jobs)
        contents = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.write_text(contents, encoding="utf-8")
        else:
            print(contents, end="")
    except (CurrentViewError, OSError, KeyError, TypeError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
