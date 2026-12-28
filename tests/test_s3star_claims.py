"""Negative fixtures for GitHub first-winner S3* claim control (#194)."""
from __future__ import annotations

import base64
import importlib.util
import json
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "scripts" / "s3star_claims.py"
SPEC = importlib.util.spec_from_file_location("s3star_claims", PATH)
assert SPEC and SPEC.loader
s = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(s)

P = {
    "wave": "S3STAR-INDEX-BATCH-20261011-W001", "batch": 1302,
    "kind": "semantic", "row": 1, "epoch": 0, "source_sha": "a" * 40,
    "index_sha": "b" * 40, "actor": "audit-context-a", "claim_id": "claim-context-a",
    "manifest": "https://github.com/opensiro/vsm-oss-organization/issues/188#issuecomment-6107447382",
}
ISSUE = "https://github.com/opensiro/vsm-oss-organization/issues/188"


class InMemoryGitHub:
    """No network, but POST /git/refs has actual atomic-create / 422 semantics."""

    def __init__(self):
        self.refs = {"refs/heads/main": "f" * 40}
        self.commits = {"f" * 40: {"tree": {"sha": "tree-main"}}}
        self.files = {}
        self.counter = 0

    def request(self, method, path, data=None):
        self.counter += 1
        if method == "GET" and path.startswith("/git/ref/"):
            key = "refs/" + path[len("/git/ref/"):]
            if key not in self.refs:
                raise s.GitHubError(404, "not found")
            return {"ref": key, "object": {"type": "commit", "sha": self.refs[key]}}
        if method == "GET" and path.startswith("/git/commits/"):
            return self.commits[path.split("/")[-1]]
        if method == "GET" and path.startswith("/contents/"):
            file, sha = path[len("/contents/"):].split("?ref=")
            if (sha, file) not in self.files:
                raise s.GitHubError(404, "missing")
            return {"encoding": "base64", "content": base64.b64encode(
                json.dumps(self.files[(sha, file)]).encode()).decode()}
        if method == "POST" and path == "/git/trees":
            tree_sha = f"t{self.counter:039d}"
            self.files[(tree_sha, data["tree"][0]["path"])] = json.loads(data["tree"][0]["content"])
            return {"sha": tree_sha}
        if method == "POST" and path == "/git/commits":
            sha = f"c{self.counter:039d}"
            self.commits[sha] = {"tree": {"sha": data["tree"]}}
            for (tree, filename), value in list(self.files.items()):
                if tree == data["tree"]:
                    self.files[(sha, filename)] = value
            return {"sha": sha}
        if method == "POST" and path == "/git/refs":
            if data["ref"] in self.refs:
                raise s.GitHubError(422, "already exists")
            self.refs[data["ref"]] = data["sha"]
            return {"ref": data["ref"]}
        raise AssertionError((method, path))


class S3StarClaimTests(unittest.TestCase):
    def setUp(self):
        self.api = InMemoryGitHub()
        self.payload = dict(P)

    def test_first_claimant_wins_and_idempotent_retry_stays_locked(self):
        self.assertEqual(s.claim(self.api, self.payload)["status"], "RECORDED")
        other = dict(P, actor="audit-context-b", claim_id="claim-context-b")
        self.assertEqual(s.claim(self.api, other)["status"], "LOCKED")
        self.assertEqual(s.claim(self.api, self.payload)["status"], "LOCKED")
        self.assertEqual(s.event(self.api, P, "claim")["actor"], P["actor"])

    def test_simultaneous_create_race_uses_server_side_422(self):
        other = dict(P, actor="audit-context-b", claim_id="claim-context-b")
        self.assertEqual(s.create_event(self.api, P, "claim")["status"], "RECORDED")
        self.assertEqual(s.create_event(self.api, other, "claim")["status"], "LOCKED")

    def test_nonowner_or_stale_source_cannot_finalize(self):
        s.claim(self.api, P)
        for bad in (dict(P, claim_id="claim-context-b", actor="audit-context-b"),
                    dict(P, source_sha="c" * 40)):
            with self.assertRaisesRegex(s.AuditLockError, "nonowner|changed"):
                s.finalize(self.api, bad, "PASS", ISSUE)
        self.assertEqual("RECORDED", s.finalize(self.api, P, "PASS", ISSUE)["status"])
        self.assertEqual("LOCKED", s.finalize(self.api, P, "FINDING", ISSUE)["status"])

    def test_claimed_source_memo_not_a_terminal_outcome(self):
        s.claim(self.api, P)
        self.assertIsNone(s.event(self.api, P, "terminal"))
        self.assertEqual(s.verify_slots(self.api, [dict(P)])["unique"], 0)

    def test_evidence_url_and_invalid_actor_or_source_fail_closed(self):
        for key, value in (("actor", "AI"), ("source_sha", "main"), ("manifest", "https://example.org")):
            with self.assertRaises(s.AuditLockError):
                s.claim(self.api, dict(P, **{key: value}))
        s.claim(self.api, P)
        with self.assertRaises(s.AuditLockError):
            s.finalize(self.api, P, "PASS", "https://example.org/no-evidence")

    def test_corrupt_published_event_fails_closed(self):
        s.claim(self.api, P)
        sha = self.api.refs[s.reference(P, "claim")]
        self.api.files[(sha, s.record_path(P, "claim"))]["slot"]["row"] = 10
        with self.assertRaisesRegex(s.AuditLockError, "invalid or unrelated"):
            s.finalize(self.api, P, "PASS", ISSUE)

    def test_w001_1314_and_1315_duplicate_comments_do_not_inflate(self):
        receipts = []
        for batch in (1314, 1315):
            for row in (1, 5, 10):
                x = dict(wave=P["wave"], batch=batch, kind="semantic", row=row,
                         claim_id=f"legacy-{batch}-{row}", outcome="PASS", verified_owner=True)
                receipts.extend((x, x.copy()))
        r = s.reduce_receipts(receipts)
        self.assertEqual((r["unique"], r["semantic"], r["supplements"]), (6, 6, 6))
        receipts[-1] = dict(receipts[-1], outcome="FINDING")
        with self.assertRaisesRegex(s.AuditLockError, "conflicting"):
            s.reduce_receipts(receipts)

    def test_disjoint_wave_and_lifecycle_slot(self):
        a = s.claim(self.api, P)
        wave = dict(P, wave="S3STAR-INDEX-BATCH-20261011-W002")
        lifecycle = dict(P, kind="lifecycle")
        self.assertNotEqual(a["ref"], s.claim(self.api, wave)["ref"])
        self.assertNotEqual(a["ref"], s.claim(self.api, lifecycle)["ref"])

    def test_yield_does_not_count_as_completed_audit(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "YIELDED", ISSUE)
        self.assertEqual(s.verify_slots(self.api, [dict(P)])["unique"], 0)

    def test_handoff_requires_yield_or_maintainer_override(self):
        s.claim(self.api, P)
        new = dict(P, epoch=1, actor="audit-context-c", claim_id="claim-context-c")
        key = "records/s3star/handoffs/" + s.base(P) + ".json"
        auth = dict(schema="s3star-handoff-v1", active_epoch=1,
                    previous_claim_id=P["claim_id"],
                    next_claim_id=new["claim_id"], next_actor=new["actor"],
                    authorization_pr="https://github.com/opensiro/vsm-oss-organization/pull/999")
        self.api.files[("f" * 40, key)] = auth
        with self.assertRaisesRegex(s.AuditLockError, "YIELDED"):
            s.claim(self.api, new)
        auth["maintainer_override_issue"] = "https://github.com/opensiro/vsm-oss-organization/issues/194"
        self.assertEqual(s.claim(self.api, new)["status"], "RECORDED")
        with self.assertRaisesRegex(s.AuditLockError, "superseded"):
            s.finalize(self.api, P, "PASS", ISSUE)

    def test_handoff_is_exactly_bound_to_next_claimant(self):
        s.claim(self.api, P)
        auth = dict(schema="s3star-handoff-v1", active_epoch=1,
                    previous_claim_id=P["claim_id"], next_claim_id="claim-context-c",
                    next_actor="audit-context-c",
                    authorization_pr="https://github.com/opensiro/vsm-oss-organization/pull/999",
                    maintainer_override_issue="https://github.com/opensiro/vsm-oss-organization/issues/194")
        self.api.files[("f" * 40, "records/s3star/handoffs/" + s.base(P) + ".json")] = auth
        with self.assertRaisesRegex(s.AuditLockError, "unassigned"):
            s.claim(self.api, dict(P, epoch=1, claim_id="claim-context-d", actor="audit-context-d"))

    def record(self, payload, event):
        commit = self.api.refs[s.reference(payload, event)]
        return self.api.files[(commit, s.record_path(payload, event))]

    def handoff(self):
        new = dict(P, epoch=1, claim_id="claim-context-b", actor="audit-context-b")
        key = "records/s3star/handoffs/" + s.base(P) + ".json"
        data = dict(schema="s3star-handoff-v1", active_epoch=1, previous_claim_id=P["claim_id"],
                    next_claim_id=new["claim_id"], next_actor=new["actor"],
                    authorization_pr="https://github.com/opensiro/vsm-oss-organization/pull/999")
        self.api.files[("f" * 40, key)] = data
        return new, data

    def test_verified_coverage_binds_requested_identity_and_frozen_scope(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "FINDING", ISSUE)
        before = self.api.refs.copy()
        for key, value in (("index_sha", "c" * 40), ("source_sha", "d" * 40),
                           ("manifest", P["manifest"] + "0"), ("claim_id", "claim-other"),
                           ("actor", "audit-context-other"), ("epoch", 1), ("row", True),
                           ("batch", 1302.0), ("epoch", False), ("source_sha", None)):
            with self.subTest(key=key), self.assertRaises(s.AuditLockError):
                s.verify_slots(self.api, [dict(P, **{key: value})])
        self.assertEqual(self.api.refs, before)
        r = s.verify_slots(self.api, [P, P])
        self.assertEqual((r["unique"], r["pinned"], r["supplements"]), (1, 1, 1))

    def test_original_revision_lengths_are_distinct_from_index_revision(self):
        for size in (39, 41, 63, 65):
            with self.subTest(size=size), self.assertRaises(s.AuditLockError):
                s.claim(self.api, dict(P, source_sha="c" * size))
        with self.assertRaises(s.AuditLockError):
            s.claim(self.api, dict(P, index_sha="b" * 64))
        payload = dict(P, source_sha=P["source_sha"] + "F" * 24)
        s.claim(self.api, payload)
        s.finalize(self.api, payload, "INSUFFICIENT", ISSUE)
        self.assertEqual(s.verify_slots(self.api, [payload])["pinned"], 1)
        with self.assertRaises(s.AuditLockError):
            s.verify_slots(self.api, [P])

    def test_corrupt_matching_records_are_not_a_verified_pair(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "PASS", ISSUE)
        first, last = self.record(P, "claim"), self.record(P, "terminal")
        scope = {k: P[k] for k in ("wave", "batch", "kind", "row")}
        for key, value in (("actor", "AI"), ("claim_id", None), ("source_sha", "main"),
                           ("index_sha", "sha"), ("manifest", "unverified")):
            first[key] = last[key] = value
            with self.subTest(key=key), self.assertRaises(s.AuditLockError):
                s.verify_slots(self.api, [scope])
            del first[key], last[key]
            with self.subTest(missing=key), self.assertRaises(s.AuditLockError):
                s.verify_slots(self.api, [scope])
            first[key] = last[key] = P[key]
        for key, values in (("evidence_url", [None, "https://example.org/", ISSUE + "#issuecomment-0"]),
                            ("outcome", [None, "NOT_A_VERDICT", ""])):
            saved = last.pop(key)
            with self.subTest(missing=key), self.assertRaises(s.AuditLockError):
                s.verify_slots(self.api, [P])
            for value in values:
                last[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(s.AuditLockError):
                    s.verify_slots(self.api, [P])
            last[key] = saved
        last["slot"]["row"] = True
        with self.assertRaises(s.AuditLockError):
            s.verify_slots(self.api, [P])

    def test_readback_checks_handoff_identity_and_predecessor_evidence(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "YIELDED", ISSUE)
        next_owner, handoff = self.handoff()
        with self.assertRaises(s.AuditLockError):
            s.claim(self.api, dict(next_owner, index_sha="d" * 40))
        terminal = self.record(P, "terminal")
        terminal["actor"] = "unrelated-actor"
        with self.assertRaises(s.AuditLockError):
            s.claim(self.api, next_owner)
        terminal["actor"] = P["actor"]
        s.claim(self.api, next_owner)
        s.finalize(self.api, next_owner, "PASS", ISSUE)
        self.assertEqual(s.verify_slots(self.api, [next_owner])["pinned"], 1)
        with self.assertRaises(s.AuditLockError):
            s.verify_slots(self.api, [P])
        handoff["next_actor"] = "other-actor"
        with self.assertRaises(s.AuditLockError):
            s.verify_slots(self.api, [next_owner])
        with self.assertRaises(s.AuditLockError):
            s.finalize(self.api, next_owner, "PASS", ISSUE)

    def test_discovery_cannot_hide_a_changed_successor_snapshot(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "YIELDED", ISSUE)
        new, _ = self.handoff()
        s.claim(self.api, new)
        s.finalize(self.api, new, "PASS", ISSUE)
        for event in ("claim", "terminal"):
            self.record(new, event)["source_sha"] = "e" * 40
        scope = {k: P[k] for k in ("wave", "batch", "kind", "row")}
        with self.assertRaisesRegex(s.AuditLockError, "frozen"):
            s.verify_slots(self.api, [scope])

    def two_handoffs(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "YIELDED", ISSUE)
        second, handoff = self.handoff()
        s.claim(self.api, second)
        s.finalize(self.api, second, "YIELDED", ISSUE)
        third = dict(P, epoch=2, claim_id="claim-context-c", actor="audit-context-c")
        handoff.update(active_epoch=2, previous_claim_id=second["claim_id"],
                       next_claim_id=third["claim_id"], next_actor=third["actor"])
        return third, handoff

    def test_second_handoff_still_needs_the_original_frozen_claim(self):
        third, _ = self.two_handoffs()
        s.claim(self.api, third)
        s.finalize(self.api, third, "PASS", ISSUE)
        self.assertEqual(1, s.verify_slots(self.api, [third])["pinned"])
        for key, changed in (("source_sha", "c" * 40), ("index_sha", "d" * 40),
                             ("manifest", P["manifest"] + "1")):
            with self.subTest(key=key):
                for event in ("claim", "terminal"):
                    self.record(P, event)[key] = changed
                with self.assertRaisesRegex(s.AuditLockError, "frozen"):
                    s.verify_slots(self.api, [third])
                for event in ("claim", "terminal"):
                    self.record(P, event)[key] = P[key]
        del self.api.refs[s.reference(P, "claim")]
        with self.assertRaisesRegex(s.AuditLockError, "predecessor"):
            s.verify_slots(self.api, [third])

    def test_handoff_cannot_recycle_an_earlier_claim_id_even_with_override(self):
        third, handoff = self.two_handoffs()
        handoff["maintainer_override_issue"] = ISSUE
        before = self.api.refs.copy()
        for used in (P["claim_id"], handoff["previous_claim_id"]):
            handoff["next_claim_id"] = used
            with self.subTest(claim_id=used), self.assertRaisesRegex(s.AuditLockError, "reused"):
                s.claim(self.api, dict(third, claim_id=used))
        self.assertEqual(before, self.api.refs)

    def test_earlier_override_can_leave_a_claim_without_a_terminal(self):
        s.claim(self.api, P)
        second, handoff = self.handoff()
        handoff["maintainer_override_issue"] = ISSUE
        s.claim(self.api, second)
        s.finalize(self.api, second, "YIELDED", ISSUE)
        third = dict(P, epoch=2, claim_id="claim-context-c", actor="audit-context-c")
        handoff.pop("maintainer_override_issue")
        handoff.update(active_epoch=2, previous_claim_id=second["claim_id"],
                       next_claim_id=third["claim_id"], next_actor=third["actor"])
        s.claim(self.api, third)
        s.finalize(self.api, third, "FINDING", ISSUE)
        self.assertEqual(1, s.verify_slots(self.api, [third])["pinned"])

    def test_main_change_during_preparation_blocks_claim_and_terminal_tags(self):
        for state in ("claim", "terminal"):
            for step in ("commit", "lookup"):
                with self.subTest(state=state, step=step):
                    api = InMemoryGitHub()
                    if state == "terminal":
                        s.claim(api, P)
                    original = api.request

                    def advance(method, path, data=None):
                        if ((step == "commit" and path == "/git/commits")
                                or (step == "lookup" and path.startswith("/git/ref/tags/"))):
                            api.refs["refs/heads/main"] = "d" * 40
                            api.commits["d" * 40] = {"tree": {"sha": "updated-main"}}
                        return original(method, path, data)

                    api.request = advance
                    with self.assertRaisesRegex(s.AuditLockError, "main moved"):
                        if state == "claim":
                            s.claim(api, P)
                        else:
                            s.finalize(api, P, "PASS", ISSUE)
                    self.assertNotIn(s.reference(P, state), api.refs)

    def test_moving_main_or_wrong_ref_fails_closed(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "PASS", ISSUE)
        original = self.api.request

        def read(method, path, data=None):
            self.assertEqual(method, "GET")
            answer = original(method, path, data)
            if path == "/git/ref/heads/main":
                self.api.refs["refs/heads/main"] = "d" * 40
            return answer

        self.api.request = read
        with self.assertRaisesRegex(s.AuditLockError, "main moved"):
            s.verify_slots(self.api, [P])
        self.api.refs["refs/heads/main"] = "f" * 40
        self.api.refs[s.reference(P, "terminal")] = "main"
        with self.assertRaisesRegex(s.AuditLockError, "ref target"):
            s.verify_slots(self.api, [P])

    def test_ambiguous_or_malformed_handoff_files_do_not_count(self):
        class Corrupt:
            def __init__(self, value):
                self.value = value

            def request(self, method, path):
                return {"encoding": "base64", "content": self.value}

        for value in ("not-base64", base64.b64encode(b'[]').decode(),
                      base64.b64encode(b'{"active_epoch":1,"active_epoch":2}').decode()):
            with self.subTest(value=value), self.assertRaises(s.AuditLockError):
                s.file_at(Corrupt(value), "e" * 40, "handoff.json")

    def test_mixed_coverage_reports_pins_once_per_slot(self):
        discovery = {k: P[k] for k in ("wave", "batch", "kind", "row")}
        extra = dict(P, kind="lifecycle")
        for payload in (P, extra):
            s.claim(self.api, payload)
            s.finalize(self.api, payload, "PASS", ISSUE)
        result = s.verify_slots(self.api, [discovery, P, dict(discovery, kind="lifecycle")])
        self.assertEqual(result, {"unique": 2, "pinned": 1, "supplements": 1,
                                  "semantic": 1, "lifecycle": 1})

    def test_override_requires_an_organization_issue(self):
        s.claim(self.api, P)
        next_owner, handoff = self.handoff()
        for invalid in (True, "external", ISSUE + "/x", "https://example.org/issues/1"):
            handoff["maintainer_override_issue"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(s.AuditLockError):
                s.claim(self.api, next_owner)

    def test_conflicting_verified_actors_or_revisions_do_not_collapse(self):
        good = dict(P, outcome="PASS", verified_owner=True, evidence_url=ISSUE)
        for key, value in (("actor", "other-auditor"), ("epoch", 1), ("manifest", P["manifest"] + "1"),
                           ("source_sha", "c" * 40), ("index_sha", "d" * 40)):
            with self.subTest(key=key), self.assertRaisesRegex(s.AuditLockError, "conflicting"):
                s.reduce_receipts([good, dict(good, **{key: value})])

    def test_blocked_terminal_cannot_provide_frozen_coverage(self):
        s.claim(self.api, P)
        s.finalize(self.api, P, "BLOCKED", ISSUE)
        results = s.verify_slots(self.api, [P])
        self.assertEqual((results["unique"], results["pinned"]), (0, 0))

    def test_verified_coverage_reads_tags_not_author_issued_numbers(self):
        scope = {k: P[k] for k in ("wave", "batch", "kind", "row")}
        s.claim(self.api, P)
        self.assertEqual(s.verify_slots(self.api, [scope])["unique"], 0)
        s.finalize(self.api, P, "PASS", ISSUE)
        r = s.verify_slots(self.api, [scope, scope])
        self.assertEqual((r["unique"], r["supplements"], r["pinned"]), (1, 1, 0))
        self.assertEqual(s.reduce_receipts([dict(scope, outcome="PASS")])["unique"], 0)


if __name__ == "__main__":
    unittest.main()
