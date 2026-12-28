"""No live GitHub authorization or S3 action: source-receipt fixture contracts."""
from __future__ import annotations
import importlib.util
import hashlib
import json
from unittest.mock import patch
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "modes" / "s3-autonomous"

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

runtime = load("runtime_entry")
gh = runtime.github_s1_receipts
bridge = load("s3star_intake")
TARGET = "https://github.com/opensiro/awesome-vsm-harness/issues/7"
OTHER = "https://github.com/opensiro/vsm-harness-index/issues/1567"
ADMIT = TARGET + "#issuecomment-17"
DELIVER = TARGET + "#issuecomment-18"
ACK = TARGET + "#issuecomment-19"
PR = "https://github.com/opensiro/awesome-vsm-harness/pull/12"
COMMIT = "a" * 40

def admission():
    return {
        "return_target": TARGET,
        "commitment_id": "canonical-publication-continuity",
        "s1_admission_comment_url": ADMIT,
        "nonlocal_evidence_refs": [TARGET, OTHER]
    }

def action():
    return {
        "status": "S1_RETURN_SENT_EFFECT_UNVERIFIED",
        "closed": False,
        "return_target": TARGET,
        "transport_url": DELIVER,
        "transport_login": "s3-bot",
        "owner_class": "agent",
        "actor_execution_id": "example-agent",
        "grant_owner_receipt": "https://github.com/opensiro/vsm-oss-organization/issues/5#issuecomment-42",
        "commitment_id": "canonical-publication-continuity",
        "instruction": "Repair the named curated link after checking the canonical row",
        "selected_class": "REQUIRE_REPAIR",
        "evidence_refs": [TARGET, OTHER],
        "S1_acknowledgement_ref": None,
        "S1_effect_refs": []
    }

def wire():
    # Build the pre-existing V1 wire format independently of the sender.
    fields = ("actor_execution_id", "grant_owner_receipt", "selected_class",
              "instruction", "evidence_refs", "return_target", "commitment_id")
    record = {k: action()[k] for k in fields}
    raw = json.dumps(record, sort_keys=True, separators=(",", ":"))
    key = "sha256:" + hashlib.sha256(raw.encode()).hexdigest()
    sent = "OPENSIRO_S3_D1A_RETURN_V1\n" + json.dumps(
        {"id": key, "action": record}, sort_keys=True, separators=(",", ":"))
    ack = "OPENSIRO_S1_ACK_V1\n" + json.dumps(
        {"verdict": "ACK", "transport_url": DELIVER, "action_id": key})
    return key, sent, ack


def fixture():
    base = "/repos/opensiro/"
    _, sent, ack = wire()
    obj = {}
    obj[base + "awesome-vsm-harness/issues/7"] = {
        "html_url": TARGET, "state": "open", "title": "curation obligation"}
    obj[base + "vsm-harness-index/issues/1567"] = {
        "html_url": OTHER, "state": "open", "title": "canonical status"}
    for n,user,time,body in (
        (17,"s1owner","2026-10-15T11:00:00Z",
         gh.HEADER + json.dumps({
             "verdict": "ADMIT", "target": TARGET,
             "commitment_id": "canonical-publication-continuity"
         })),
        (18,"s3-bot","2026-10-15T12:00:00Z",sent),
        (19,"s1owner","2026-10-15T13:00:00Z",ack)):
        obj[base + "awesome-vsm-harness/issues/comments/" + str(n)] = {
            "html_url": TARGET + "#issuecomment-" + str(n),
            "created_at": time, "updated_at": time, "body": body, "user": {"login": user}}
    for user in ("s1owner","repairer"):
        obj[base + "awesome-vsm-harness/collaborators/" + user + "/permission"] = {
            "permission":"write"}
    obj[base + "awesome-vsm-harness/pulls/12"] = {
        "html_url": PR, "merged": True, "merged_at": "2026-10-15T14:00:00Z",
        "merge_commit_sha": COMMIT, "changed_files": 1,
        "body": "Fix " + TARGET + " after " + DELIVER,
        "user": {"login":"repairer"}
    }
    return obj

class GitHubS1Facts(unittest.TestCase):
    def make(self, records=None):
        data = fixture() if records is None else records
        def read(path):
            if path not in data:
                raise gh.GitHubEvidenceError("API missing: fail closed")
            return data[path]
        return gh.GitHubS1Reader(fetch=read)

    def test_current_s1_admission_is_factual_only(self):
        got = self.make().read_s1_admission(admission())
        self.assertTrue(got["admitted"])
        self.assertFalse(got["nonlocal_right_verified"])
        self.assertFalse(got["s1_s2_s5_falsifiers_checked"])

    def test_untrusted_comment_author_and_missing_admission_are_denied(self):
        records = fixture()
        records["/repos/opensiro/awesome-vsm-harness/collaborators/s1owner/permission"] = {
            "permission":"read"}
        with self.assertRaisesRegex(gh.GitHubEvidenceError,"write/maintain"):
            self.make(records).read_s1_admission(admission())
        with self.assertRaises(gh.GitHubEvidenceError):
            self.make().read_s1_admission({**admission(),
                  "s1_admission_comment_url": OTHER + "#issuecomment-19"})

    def test_distinct_s1_sources_required(self):
        with self.assertRaisesRegex(gh.GitHubEvidenceError,"two real S1"):
            self.make().read_s1_admission({
                **admission(), "nonlocal_evidence_refs":[TARGET,TARGET]})

    def test_v1_sender_and_reader_use_the_same_action_bytes(self):
        action_id, body = runtime.github_s1_delivery.delivery_message(action())
        self.assertEqual(wire()[:2], (action_id, body))
        self.assertEqual(action_id, json.loads(body.splitlines()[1])["id"])

    def test_duplicate_admission_fields_do_not_establish_admission(self):
        records = fixture()
        comment = records["/repos/opensiro/awesome-vsm-harness/issues/comments/17"]
        comment["body"] = comment["body"].replace('{"verdict"', '{"verdict":"DECLINE","verdict"')
        with self.assertRaises(gh.GitHubEvidenceError):
            self.make(records).read_s1_admission(admission())

    def test_merged_pr_is_factual_evidence_only(self):
        result = self.make().verify_s1_return(action(),
                         acknowledgement_ref=ACK,effect_pr_ref=PR)
        self.assertFalse(result["effect_verified"])
        self.assertEqual(wire()[0], result["action_id"])
        self.assertEqual(DELIVER, result["transport_url"])
        self.assertEqual([PR, PR.split("/pull/")[0] + "/commit/" + COMMIT], result["effect_refs"])
        with self.assertRaises(runtime.s1_feedback.FeedbackError):
            runtime.s1_feedback.reconcile(action(), fetch_verified_s1_result=lambda _: result)

    def test_same_actor_fake_ack_fails(self):
        records=fixture()
        records["/repos/opensiro/awesome-vsm-harness/issues/comments/19"]["user"]["login"]="s3-bot"
        records["/repos/opensiro/awesome-vsm-harness/collaborators/s3-bot/permission"]={"permission":"write"}
        with self.assertRaisesRegex(gh.GitHubEvidenceError,"self-attest"):
            self.make(records).verify_s1_return(action(),acknowledgement_ref=ACK,effect_pr_ref=PR)

    def test_only_exact_positive_acknowledgement_counts(self):
        actual = wire()[2]
        for body in ("", "Acknowledged", "Declined. Out of scope.",
                     actual.replace('"ACK"', '"REJECT"'),
                     actual.replace(DELIVER, DELIVER + "0"),
                     actual.replace("sha256:", "sha256:0"),
                     actual.replace('{"verdict"', '{"verdict":"REJECT","verdict"'),
                     actual + " trailing text"):
            records = fixture()
            records["/repos/opensiro/awesome-vsm-harness/issues/comments/19"]["body"] = body
            with self.subTest(body=body), self.assertRaises(gh.GitHubEvidenceError):
                self.make(records).verify_s1_return(action(), acknowledgement_ref=ACK, effect_pr_ref=PR)

    def test_delivery_is_bound_to_sender_action_and_original_timestamp(self):
        for changes in ({"instruction": "Different task"}, {"selected_class": "CONTINUE"},
                        {"transport_login": "someone-else"}, {"actor_execution_id": "other"},
                        {"S1_effect_refs": [PR]}, {"S1_acknowledgement_ref": ACK}):
            with self.subTest(changes=changes), self.assertRaises(gh.GitHubEvidenceError):
                self.make().verify_s1_return({**action(), **changes}, acknowledgement_ref=ACK, effect_pr_ref=PR)
        for number, changes in (("18", {"body": "Unrelated delivery"}),
                                ("18", {"user": {}}),
                                ("18", {"updated_at": "2026-10-15T13:03:00Z"}),
                                ("19", {"updated_at": "2026-10-15T15:00:00Z"})):
            records = fixture()
            records["/repos/opensiro/awesome-vsm-harness/issues/comments/" + number].update(changes)
            with self.subTest(comment=number, changes=changes), self.assertRaises(gh.GitHubEvidenceError):
                self.make(records).verify_s1_return(action(), acknowledgement_ref=ACK, effect_pr_ref=PR)

    def test_transport_actor_cannot_be_ack_or_pr_author_under_different_case(self):
        for route in ("issues/comments/19", "pulls/12"):
            records = fixture()
            prefix = "/repos/opensiro/awesome-vsm-harness/"
            records[prefix + route]["user"]["login"] = "S3-Bot"
            records[prefix + "collaborators/S3-Bot/permission"] = {"permission": "write"}
            with self.subTest(route=route), self.assertRaises(gh.GitHubEvidenceError):
                self.make(records).verify_s1_return(action(), acknowledgement_ref=ACK, effect_pr_ref=PR)

    def test_exact_issue_and_comment_links_in_markdown(self):
        records = fixture()
        pr = records["/repos/opensiro/awesome-vsm-harness/pulls/12"]
        for body in (DELIVER, TARGET + "2 " + DELIVER, TARGET + " " + DELIVER + "0",
                     TARGET + " " + DELIVER + "/diff", TARGET + "?ref=x " + DELIVER):
            pr["body"] = body
            with self.subTest(body=body), self.assertRaises(gh.GitHubEvidenceError):
                self.make(records).verify_s1_return(action(), acknowledgement_ref=ACK, effect_pr_ref=PR)
        pr["body"] = "[work](" + TARGET + ") after <" + DELIVER + ">."
        self.make(records).verify_s1_return(action(), acknowledgement_ref=ACK, effect_pr_ref=PR)

    def test_composed_feedback_requires_independent_review_of_this_merge(self):
        def review(pending, facts):
            self.assertEqual(pending, action())
            self.assertEqual(facts["effect_refs"][1].split("/")[-1], COMMIT)
            return {**facts, "effect_verified": True, "s1_owner_verified": True,
                    "s1_independent_of_s3_actor": True}

        def run(verifier):
            return runtime.reconcile_s1(action(), acknowledgement_ref=ACK,
                                        effect_pr_ref=PR, verify_s1_effect=verifier)

        with patch.object(runtime.github_rest, "GitHubREST") as host:
            host.return_value.get.side_effect = fixture().__getitem__
            with self.assertRaises(runtime.s1_feedback.FeedbackError):
                run(None)
            host.assert_not_called()
            for change in ({"effect_verified": False}, {"s1_owner_verified": False},
                           {"s1_independent_of_s3_actor": False}, {"action_id": "different"},
                           {"transport_url": ACK}, {"acknowledgement_ref": DELIVER},
                           {"effect_refs": [PR]}, {"effect_refs": [PR, PR + "0"]}):
                with self.subTest(change=change), self.assertRaises(runtime.s1_feedback.FeedbackError):
                    run(lambda a, facts: {**review(a, facts), **change})
            with self.assertRaises(runtime.s1_feedback.FeedbackError):
                run(lambda a, facts: True)

            def mutate(a, facts):
                facts["effect_refs"].clear()
                return {**facts, "effect_verified": True, "s1_owner_verified": True,
                        "s1_independent_of_s3_actor": True}

            with self.assertRaises(runtime.s1_feedback.FeedbackError):
                run(mutate)
            result = run(review)
            self.assertTrue(result["closed"])
            self.assertEqual(ACK, result["S1_acknowledgement_ref"])
            self.assertEqual([PR, PR.split("/pull/")[0] + "/commit/" + COMMIT], result["S1_effect_refs"])

    def test_unmerged_unlinked_and_stale_effect_fail(self):
        for key,value in (
          ("merged_at",None),
          ("merged",False),
          ("merged_at","2026-10-15T13:00:00Z"),
          ("body","This PR has no link to the S3 returned instruction"),
          ("merged_at","2026-10-15T12:20:00Z"),
          ("changed_files",0),
        ):
            records=fixture()
            records["/repos/opensiro/awesome-vsm-harness/pulls/12"][key]=value
            with self.assertRaises(gh.GitHubEvidenceError):
                self.make(records).verify_s1_return(action(),acknowledgement_ref=ACK,effect_pr_ref=PR)

    def test_no_s1_api_proof_from_url_shape(self):
        with self.assertRaises(gh.GitHubEvidenceError):
            self.make({}).read_s1_admission(admission())

class S3StarIntake(unittest.TestCase):
    def finding(self):
        return {
            "outcome":"FINDING",
            "return_target":TARGET,
            "commitment_id":"canonical-publication-continuity",
            "audit_receipt_ref":"https://github.com/opensiro/vsm-oss-organization/issues/188",
            "complementary_evidence_refs":[OTHER],
            "material_whole_system_relevance":True
        }

    def test_source_verified_finding_is_only_unadmitted_candidate(self):
        data=bridge.as_candidate(self.finding(),audit_source_verified=True)
        self.assertEqual("UNADMITTED_S3_CANDIDATE_FROM_S3STAR",data["status"])
        self.assertIsNone(data["selected_class"])
        self.assertEqual([], data["S1_effect_refs"])

    def test_audit_label_alone_never_grants_s3_authority(self):
        with self.assertRaises(bridge.AuditBridgeError):
            bridge.as_candidate(self.finding(),audit_source_verified=False)
        for change in ({"outcome":"PASS"},{"material_whole_system_relevance":False},
                       {"commitment_id":"unrelated"}):
            with self.assertRaises(bridge.AuditBridgeError):
                bridge.as_candidate({**self.finding(),**change},audit_source_verified=True)

if __name__=="__main__":
    unittest.main()
