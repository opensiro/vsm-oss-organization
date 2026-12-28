"""Read-only S3-source-view regression tests; not a VSM functional assessment."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest import mock

PATH = Path(__file__).resolve().parents[1] / "scripts" / "collect_s3_current_view.py"
SPEC = importlib.util.spec_from_file_location("collect_s3_current_view", PATH)
assert SPEC and SPEC.loader
s = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = s
SPEC.loader.exec_module(s)
SHA = "a" * 40


def fake_api(*, issue_count=1, missing=False):
    def get(path):
        for repo in s.REPOSITORIES:
            if path == f"/repos/{repo}":
                return {"default_branch": "main"}
            if path == f"/repos/{repo}/branches/main":
                return {"commit": {"sha": SHA}}
            if path.startswith(f"/repos/{repo}/issues?"):
                if missing:
                    return None
                page = int(path.rsplit("page=", 1)[-1])
                rows = [{
                    "number": i + 1, "title": f"Issue {i}",
                    "html_url": f"https://github.com/{repo}/issues/{i+1}",
                    "updated_at": "2026-10-15T00:00:00Z",
                } for i in range(issue_count)]
                rows += [{"number": 999, "pull_request": {"url": "x"}, "title": "PR",
                          "html_url": f"https://github.com/{repo}/pull/999",
                          "updated_at": "2026-10-15T00:00:00Z"}]
                return rows[(page - 1) * s.ISSUE_LIMIT: page * s.ISSUE_LIMIT]
            if path.startswith(f"/repos/{repo}/pulls?"):
                page = int(path.rsplit("page=", 1)[-1])
                return ([{
                    "number": 999, "title": "PR", "head": {"sha": SHA},
                    "html_url": f"https://github.com/{repo}/pull/999",
                    "draft": True,
                }] if page == 1 else [])
        raise AssertionError("unlisted endpoint: " + path)
    return get

INDEX, SKILLS, AWESOME, UPSTREAM = s.REPOSITORIES
DASHBOARD = ".github/workflows/refresh-activity.yml"
WATCH = ".github/workflows/observe-issues.yml"


def scheduled(repo, filename, number, *, conclusion="success", **changes):
    record = {
        "path": filename, "event": "schedule", "id": number, "workflow_id": 58,
        "head_branch": "main", "head_sha": SHA, "run_attempt": 1,
        "html_url": f"https://github.com/{repo}/actions/runs/{number}",
        "created_at": f"2026-10-{number:02}T00:00:00Z",
        "status": "completed", "conclusion": conclusion,
    }
    return {**record, **changes}


def pages(repo, records, *, total=None):
    def get(path):
        prefix = f"/repos/{repo}/actions/runs?event=schedule&branch=main&per_page={s.RUN_LIMIT}&page="
        if not path.startswith(prefix):
            raise AssertionError(path)
        page = int(path[len(prefix):])
        return {"total_count": len(records) if total is None else total,
                "workflow_runs": records[(page - 1) * s.RUN_LIMIT:page * s.RUN_LIMIT]}
    return get


class ScheduledEvidenceTests(unittest.TestCase):
    def read(self, records, **kwargs):
        return s.scheduled_runs(pages(UPSTREAM, records, **kwargs), UPSTREAM, "main", SHA)

    def test_only_opt_in_reads_schedule_and_preserves_four_domain_boundary(self):
        calls = []
        fallback = fake_api()

        def get(path):
            calls.append(path)
            if "/actions/runs?" in path:
                return {"total_count": 0, "workflow_runs": []}
            return fallback(path)

        plain = s.collect(get)
        self.assertFalse(any("/actions/runs" in p for p in calls))
        self.assertTrue(all("scheduled_runs" not in domain for domain in plain["domains"]))
        extra = s.collect(get, include_scheduled_runs=True)
        self.assertEqual(len([p for p in calls if "/actions/runs?" in p]), 4)
        self.assertEqual(extra["classification"], s.BOUNDARY)
        self.assertEqual(extra["s3_admission"], "NOT_ASSESSED")
        self.assertEqual(len(extra["domains"]), 4)
        self.assertEqual(sum(len(d["scheduled_runs"]["workflows"]) for d in extra["domains"]), 6)
        for domain in extra["domains"]:
            self.assertEqual(domain["open_issues"][0]["work_admitted"], "UNKNOWN")
            for item in domain["scheduled_runs"]["workflows"].values():
                self.assertIsNone(item["latest"])
                self.assertIsNone(item["last_completed"])
                self.assertIsNone(item["consecutive_failures_in_sample"])

    def test_latest_pending_does_not_hide_recent_failures_or_imply_current_main(self):
        records = [scheduled(UPSTREAM, DASHBOARD, 7, conclusion="failure", head_sha="b" * 40),
                   scheduled(UPSTREAM, WATCH, 6, workflow_id=60),
                   scheduled(UPSTREAM, DASHBOARD, 5, conclusion="failure"),
                   scheduled(UPSTREAM, DASHBOARD, 8, status="in_progress", conclusion=None),
                   scheduled(UPSTREAM, DASHBOARD, 4)]
        workflows = self.read(records)["workflows"]
        self.assertEqual(workflows[DASHBOARD]["latest"]["id"], 8)
        self.assertIsNone(workflows[DASHBOARD]["latest"]["conclusion"])
        self.assertEqual(workflows[DASHBOARD]["last_completed"]["id"], 7)
        self.assertFalse(workflows[DASHBOARD]["last_completed"]["head_matches_observed_main"])
        self.assertEqual(workflows[DASHBOARD]["consecutive_failures_in_sample"], 2)
        self.assertEqual(workflows[WATCH]["consecutive_failures_in_sample"], 0)

    def test_recovery_and_different_workflow_id_break_a_failure_sequence(self):
        records = [scheduled(UPSTREAM, DASHBOARD, 9), scheduled(UPSTREAM, DASHBOARD, 8, conclusion="failure"),
                   scheduled(UPSTREAM, WATCH, 7, conclusion="failure", workflow_id=71),
                   scheduled(UPSTREAM, WATCH, 6, conclusion="failure", workflow_id=60)]
        workflows = self.read(records)["workflows"]
        self.assertEqual(workflows[DASHBOARD]["consecutive_failures_in_sample"], 0)
        self.assertEqual(workflows[WATCH]["consecutive_failures_in_sample"], 1)

    def test_unknown_or_rare_workflow_is_visible_and_history_is_bounded(self):
        extra = ".github/workflows/new.yml"
        records = [scheduled(UPSTREAM, DASHBOARD, 4), scheduled(UPSTREAM, extra, 3, workflow_id=59),
                   scheduled(UPSTREAM, WATCH, 2, workflow_id=60)]
        with mock.patch.object(s, "RUN_LIMIT", 1):
            view = self.read(records)
            self.assertEqual(view["workflows"][WATCH]["latest"]["id"], 2)
            self.assertFalse(view["workflows"][extra]["expected"])
            with mock.patch.object(s, "MAX_RUN_PAGES", 2):
                view = self.read(records)
                self.assertTrue(view["history_truncated"])
                self.assertIsNone(view["workflows"][WATCH]["latest"])
                self.assertEqual(view["sampled_runs"], 2)

    def test_wrong_trigger_repo_branch_or_malformed_run_blocks_observation(self):
        for changes in ({"event": "push"}, {"event": "workflow_dispatch"}, {"id": True},
                        {"head_branch": "different"}, {"run_attempt": 0}, {"workflow_id": None},
                        {"head_sha": "main"}, {"created_at": "yesterday"},
                        {"path": "outside.yml"}, {"status": "in_progress"},
                        {"status": "unknown", "conclusion": None}, {"conclusion": None},
                        {"html_url": f"https://github.com/{INDEX}/actions/runs/4"}):
            with self.subTest(changes=changes), self.assertRaises(s.CurrentViewError):
                self.read([scheduled(UPSTREAM, DASHBOARD, 4, **changes)])

    def test_cancelled_and_pending_are_visible_without_a_success_claim(self):
        records = [scheduled(UPSTREAM, DASHBOARD, 7, conclusion="cancelled"),
                   scheduled(UPSTREAM, DASHBOARD, 6, conclusion="failure"),
                   scheduled(UPSTREAM, WATCH, 5, workflow_id=60, status="queued", conclusion=None)]
        workflows = self.read(records)["workflows"]
        self.assertEqual(workflows[DASHBOARD]["last_completed"]["conclusion"], "cancelled")
        self.assertEqual(workflows[DASHBOARD]["consecutive_failures_in_sample"], 0)
        self.assertIsNone(workflows[WATCH]["last_completed"])
        self.assertIsNone(workflows[WATCH]["consecutive_failures_in_sample"])

    def test_partial_duplicate_unavailable_or_moving_result_set_is_rejected(self):
        one = scheduled(UPSTREAM, DASHBOARD, 1)
        with self.assertRaises(s.CurrentViewError):
            self.read([one], total=2)
        with self.assertRaises(s.CurrentViewError):
            self.read([one, one])
        with self.assertRaises(s.CurrentViewError):
            s.scheduled_runs(lambda _: None, UPSTREAM, "main", SHA)
        responses = [{"total_count": 2, "workflow_runs": [one]}, {"total_count": 1, "workflow_runs": []}]
        with mock.patch.object(s, "RUN_LIMIT", 1), self.assertRaises(s.CurrentViewError):
            s.scheduled_runs(lambda _: responses.pop(0), UPSTREAM, "main", SHA)

    def test_changed_main_during_run_collection_blocks_the_snapshot(self):
        base = fake_api()
        after = False

        def get(path):
            nonlocal after
            if "/actions/runs?" in path:
                after = True
                return {"workflow_runs": [], "total_count": 0}
            if after and "/branches/" in path:
                return {"commit": {"sha": "b" * 40}}
            return base(path)
        with self.assertRaisesRegex(s.CurrentViewError, "moved"):
            s.collect(get, include_scheduled_runs=True)


class FailedJobEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.run = scheduled(UPSTREAM, DASHBOARD, 7, conclusion="failure", run_attempt=2)
        self.step = {"number": 4, "name": "Read portfolio", "status": "completed", "conclusion": "failure"}
        self.job = {
            "id": 13, "name": "refresh", "run_id": 7, "run_attempt": 2,
            "head_branch": "main", "head_sha": SHA, "status": "completed", "conclusion": "failure",
            "html_url": f"https://github.com/{UPSTREAM}/actions/runs/7/job/13",
            "steps": [dict(self.step, number=1, name="Checkout", conclusion="success"), self.step,
                      dict(self.step, number=8, name="Publish", conclusion="skipped")],
        }
        self.route = f"/repos/{UPSTREAM}/actions/runs/7/attempts/2/jobs?per_page=100&page=1"

    def details(self, *jobs):
        def fetch(path):
            self.assertEqual(self.route, path)
            return {"total_count": len(jobs), "jobs": list(jobs)}
        return s.failure_details(fetch, UPSTREAM, "main", self.run)

    def test_only_opt_in_reads_exact_attempt_even_with_newer_pending_run(self):
        base = fake_api()
        calls = []

        def fetch(path):
            calls.append(path)
            if "/actions/runs?" in path:
                runs = []
                if path.startswith(f"/repos/{UPSTREAM}/"):
                    runs = [scheduled(UPSTREAM, DASHBOARD, 8, status="queued", conclusion=None),
                            self.run, scheduled(UPSTREAM, WATCH, 6, workflow_id=60)]
                return {"total_count": len(runs), "workflow_runs": runs}
            if path == self.route:
                return {"total_count": 1, "jobs": [self.job]}
            return base(path)

        plain = s.collect(fetch, include_scheduled_runs=True, observed_at="fixed")
        self.assertNotIn(self.route, calls)
        enriched = s.collect(fetch, include_failed_jobs=True, observed_at="fixed")
        self.assertEqual(calls.count(self.route), 1)
        domain = next(d for d in enriched["domains"] if d["repo"] == UPSTREAM)
        workflow = domain["scheduled_runs"]["workflows"][DASHBOARD]
        self.assertEqual(workflow["latest"]["id"], 8)
        self.assertEqual(workflow.pop("failure_details"), {
            "run_id": 7, "run_attempt": 2, "jobs_checked": 1,
            "failed_jobs": [{"id": 13, "name": "refresh", "html_url": self.job["html_url"],
                             "failed_steps": [{"number": 4, "name": "Read portfolio"}]}],
        })
        self.assertEqual(enriched, plain)

    def test_older_failures_cancelled_and_unexpected_workflows_do_not_trigger_job_reads(self):
        records = [scheduled(UPSTREAM, DASHBOARD, 9), self.run,
                   scheduled(UPSTREAM, WATCH, 6, conclusion="cancelled"),
                   scheduled(UPSTREAM, ".github/workflows/other.yml", 5, conclusion="failure")]
        view = s.scheduled_runs(pages(UPSTREAM, records), UPSTREAM, "main", SHA, include_failed_jobs=True)
        self.assertTrue(all("failure_details" not in w for w in view["workflows"].values()))

    def test_no_inferred_cause_when_job_or_step_evidence_is_empty(self):
        self.assertEqual(self.details()["failed_jobs"], [])
        passed = dict(self.job, id=15, html_url=f"{self.run['html_url']}/job/15", conclusion="success")
        details = self.details(passed, dict(self.job, steps=[]))
        self.assertEqual(details["jobs_checked"], 2)
        self.assertEqual(len(details["failed_jobs"]), 1)
        self.assertEqual(details["failed_jobs"][0]["failed_steps"], [])

    def test_wrong_job_identity_or_incomplete_read_blocks_details(self):
        for changes in ({"id": True}, {"run_id": 42}, {"run_attempt": 1}, {"head_branch": "feature"},
                        {"head_sha": "b" * 40}, {"html_url": self.job["html_url"].replace(UPSTREAM, INDEX)},
                        {"status": "in_progress"}, {"conclusion": None}, {"steps": None}):
            with self.subTest(changes=changes), self.assertRaises(s.CurrentViewError):
                self.details(dict(self.job, **changes))
        with self.assertRaises(s.CurrentViewError):
            self.details(self.job, self.job)
        for result in (None, {"total_count": 1, "jobs": []}, {"total_count": True, "jobs": [self.job]}):
            with self.subTest(result=result), self.assertRaises(s.CurrentViewError):
                s.failure_details(lambda _: result, UPSTREAM, "main", self.run)
        with mock.patch.object(s, "JOB_LIMIT", 0), self.assertRaises(s.CurrentViewError):
            s.failure_details(lambda _: {"total_count": 1, "jobs": [self.job]}, UPSTREAM, "main", self.run)

    def test_partial_or_ambiguous_failed_steps_are_rejected(self):
        for steps in ([self.step, self.step], [dict(self.step, name="")], [dict(self.step, status="queued")],
                      [dict(self.step, number=True)], [dict(self.step, conclusion=None)], [None]):
            with self.subTest(steps=steps), self.assertRaises(s.CurrentViewError):
                self.details(dict(self.job, steps=steps))


class TestS3ReadOnlyView(unittest.TestCase):
    def test_domains_and_pinned_main_refs_without_s3_assertions(self):
        obj = s.collect(fake_api(), observed_at="2026-10-15T00:00:00+00:00")
        self.assertEqual(4, len(s.REPOSITORIES))
        self.assertIn("opensiro/upstream", s.REPOSITORIES)
        self.assertEqual(s.BOUNDARY, obj["classification"])
        self.assertEqual("NOT_ASSESSED", obj["s3_admission"])
        self.assertEqual(len(s.REPOSITORIES), len(obj["domains"]))
        for domain in obj["domains"]:
            self.assertEqual(SHA, domain["main_sha"])
            self.assertTrue(domain["source_main"].endswith(SHA))
            self.assertEqual(1, len(domain["open_issues"]))
            self.assertEqual(1, len(domain["open_pulls"]))
            self.assertEqual("UNKNOWN", domain["open_issues"][0]["work_admitted"])
            self.assertEqual("UNKNOWN", domain["open_pulls"][0]["work_admitted"])
            self.assertTrue(domain["open_pulls"][0]["draft"])

    def test_fail_closed_if_open_issue_inventory_unavailable(self):
        with self.assertRaisesRegex(s.CurrentViewError, "unavailable"):
            s.collect(fake_api(missing=True))

    def test_reads_second_page_instead_of_silently_truncating(self):
        obj = s.collect(fake_api(issue_count=101))
        for domain in obj["domains"]:
            self.assertEqual(101, len(domain["open_issues"]))
            self.assertEqual(1, len(domain["open_pulls"]))

    def test_fails_closed_at_pagination_limit(self):
        with mock.patch.object(s, "MAX_PAGES", 2):
            with self.assertRaisesRegex(s.CurrentViewError, "pagination limit"):
                s.collect(fake_api(issue_count=250))

    def test_live_smoke_workflow_is_manual_read_only_and_bounded(self):
        workflow = (PATH.parents[1] / ".github" / "workflows"
                    / "s3-current-view.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("pull_request:", workflow)
        self.assertNotIn("schedule:", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("collect_s3_current_view.py --output", workflow)
        self.assertIn("s3-current-view-sources", workflow)
        self.assertIn("NOT_ASSESSED", workflow)
        self.assertIn('"opensiro/upstream",', workflow)
        self.assertIn("four domain source inventories", workflow)

    def test_unexpected_api_paths_rejected(self):
        with self.assertRaisesRegex(s.CurrentViewError, "refusing"):
            s.github_get("/users/test")


if __name__ == "__main__":
    unittest.main()
