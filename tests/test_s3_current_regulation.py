"""Source-first S3 standing-regulation operating-path tests, not semantic grade tests."""
from __future__ import annotations

import importlib.util
from datetime import datetime, timedelta, timezone
from contextlib import redirect_stderr
from io import StringIO
from unittest import mock
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

SRC = Path(__file__).resolve().parents[1] / "scripts" / "s3_current_regulation.py"
SPEC = importlib.util.spec_from_file_location("s3_current_regulation", SRC)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

REGISTRY = Path(__file__).resolve().parents[1] / "control" / "s3-standing-commitments.json"
GRANT = Path(__file__).resolve().parents[1] / "contracts" / "s3" / "parent-assisted-g1.md"
START = datetime(2026, 10, 14, 13, 32, 30, tzinfo=timezone.utc)
END = datetime(2026, 11, 13, 12, 0, 0, tzinfo=timezone.utc)


def temp_inputs(base: Path, *, selected="0.3.7", index_method="0.3.7"):
    org, index, skills, awesome = [base / x for x in ("org", "index", "skills", "awesome")]
    (org / "control").mkdir(parents=True)
    (org / "contracts" / "s3").mkdir(parents=True)
    (index / "data").mkdir(parents=True)
    (skills / "skills" / "assess-vsm-harness").mkdir(parents=True)
    (awesome / ".github" / "workflows").mkdir(parents=True)
    (org / "UPSTREAM_CONTRACT.json").write_text(json.dumps({
        "profile": {"version": "0.2.4"},
        "methodology": {"version": selected},
    }), encoding="utf-8")
    (org / "control" / "s3-standing-commitments.json").write_text(
        REGISTRY.read_text(encoding="utf-8"), encoding="utf-8")
    (org / "contracts" / "s3" / "parent-assisted-g1.md").write_text(
        GRANT.read_text(encoding="utf-8"), encoding="utf-8")
    (index / "data" / "active-contract.psv").write_text(
        "profile_version|methodology_version\n0.2.4|" + index_method + "\n", encoding="utf-8")
    (skills / "skills" / "assess-vsm-harness" / "VERSION").write_text(
        selected + "\n", encoding="utf-8")
    (awesome / ".github" / "workflows" / "index-consistency.yml").write_text(
        "repository: opensiro/vsm-harness-index\n"
        "run: python scripts/validate_index_consistency.py --index-dir ../index\n",
        encoding="utf-8")
    return org, index, skills, awesome


def sample_case():
    return {
        "schema_version": 1,
        "kind": "nonlocal_current_commitment",
        "commitment_id": "canonical-publication-continuity",
        "active_s1_work": [
            {"domain": "Index", "work_ref": "https://github.com/opensiro/vsm-harness-index/issues/1567",
             "admission_ref": "https://github.com/opensiro/vsm-harness-index/issues/1567",
             "commitment": "Canonical evidence remains Index-owned"},
            {"domain": "Awesome", "work_ref": "https://github.com/opensiro/awesome-vsm-harness/issues/7",
             "admission_ref": "https://github.com/opensiro/awesome-vsm-harness/issues/7",
             "commitment": "Curated downstream links remain canonical"},
        ],
        "nonlocal_evidence_refs": [
            "https://github.com/opensiro/vsm-harness-index/issues/1567",
            "https://github.com/opensiro/awesome-vsm-harness/issues/7",
        ],
        "shared_current_constraint": "Hypothetical shared current publication timing tradeoff — fixture only",
        "why_s1_s2_cannot_decide": "Fixture asserts no one S1 can decide both commitments",
        "return_target": "https://github.com/opensiro/awesome-vsm-harness/issues/7",
        "rollback_condition": "Fixture rollback once both owners acknowledge",
        "requires_owner_confirmation": True,
    }


class StandingRegulationTests(unittest.TestCase):
    def test_observes_real_shipped_operating_obligations(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        self.assertEqual("CURRENT_SHARED_CONTRACT_ALIGNED", view["current_contract_state"])
        self.assertTrue(view["awesome_consumes_canonical_index"])
        self.assertEqual(2, len(view["standing_commitments"]))
        self.assertEqual("0.3.7", view["selected_methodology"])
        self.assertIn("NOT_S3_C_GRADE", view["assessment_boundary"])

    def test_contract_drift_is_observed_not_auto_s3_decision(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp), index_method="0.3.6"))
        self.assertEqual("CURRENT_SHARED_CONTRACT_DRIFT", view["current_contract_state"])
        self.assertNotIn("chosen_option", view)

    @mock.patch.object(mod, "utc_now", new=lambda: START)
    def test_nonlocal_candidate_prepares_unselected_bounded_return_options(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        packet = mod.candidate_packet(view, sample_case())
        self.assertEqual("UNADMITTED_G1_HUMAN_OPTION_PACKET", packet["disposition"])
        self.assertEqual({"CONTINUE", "REQUIRE_REPAIR", "SET_CONSTRAINT"},
                         {o["class"] for o in packet["options"]})
        self.assertIsNone(packet["chosen_option"])
        self.assertIsNone(packet["decision_ref"])
        self.assertIsNone(packet["S1_application_ref"])
        self.assertIn("awesome-vsm-harness/issues/7", packet["return_target"])

    def test_observation_survives_expiry_without_suggesting_authority(self):
        for at, expected in ((START - timedelta(seconds=1), "NOT_YET_EFFECTIVE"),
                             (START, "IN_WINDOW_UNVERIFIED"),
                             (END - timedelta(microseconds=1), "IN_WINDOW_UNVERIFIED"),
                             (END, "EXPIRED"), (END + timedelta(days=30), "EXPIRED")):
            with self.subTest(at=at), TemporaryDirectory() as temp, mock.patch.object(
                    mod, "utc_now", new=lambda: at):
                view = mod.observe(*temp_inputs(Path(temp)))
                self.assertEqual(view["g1_local_window"]["status"], expected)
                self.assertEqual(view["current_contract_state"], "CURRENT_SHARED_CONTRACT_ALIGNED")
                if expected == "IN_WINDOW_UNVERIFIED":
                    self.assertIsNone(mod.candidate_packet(view, sample_case())["chosen_option"])
                    continue
                self.assertIsNone(view["decision_owner"])
                self.assertEqual(view["authority_envelope"], [])
                if expected == "EXPIRED":
                    report = mod.candidate_packet(view, sample_case())
                    self.assertEqual("PENDING_REVIEW", report["disposition"])
                    self.assertEqual("G1_EXPIRED", report["reason"])
                    self.assertNotIn("s5_review", report)
                    self.assertIsNone(report["owner"])
                    self.assertNotIn("options", report)
                else:
                    with self.assertRaisesRegex(mod.RegulationError, "G1"):
                        mod.candidate_packet(view, sample_case())
                for kind, route in (("local_s1_repair", "ROUTE_LOCAL_S1"),
                                    ("s5_contract_selection", "ROUTE_S5_POLICY")):
                    result = mod.candidate_packet(view, {"schema_version": 1, "kind": kind})
                    self.assertEqual(result["disposition"], route)
                    self.assertIsNone(result["owner"])
                    self.assertNotIn("options", result)

    def test_expiry_between_observation_and_packet_is_enforced(self):
        with TemporaryDirectory() as temp, mock.patch.object(mod, "utc_now", new=lambda: START):
            view = mod.observe(*temp_inputs(Path(temp)))
        with mock.patch.object(mod, "utc_now", new=lambda: END):
            report = mod.candidate_packet(view, sample_case())
        self.assertEqual("PENDING_REVIEW", report["disposition"])
        self.assertEqual("EXPIRED", report["g1_local_window"]["status"])
        self.assertEqual(END.isoformat(), report["observed_at_utc"])
        self.assertIsNone(report["owner"])
        self.assertEqual([], report["authority_envelope"])
        self.assertNotIn("options", report)
        self.assertNotIn("s5_review", report)

    def test_ambiguous_window_or_unapproved_classes_block_observation(self):
        with TemporaryDirectory() as temp:
            paths = temp_inputs(Path(temp))
            grant = paths[0] / "contracts" / "s3" / GRANT.name
            grant.write_text(GRANT.read_text() * 2)
            with self.assertRaisesRegex(mod.RegulationError, "G1"):
                mod.observe(*paths)
            grant.write_text(GRANT.read_text())
            reg = paths[0] / "control" / REGISTRY.name
            data = json.loads(reg.read_text())
            data["granted_classes"].append("STOP")
            reg.write_text(json.dumps(data))
            with self.assertRaisesRegex(mod.RegulationError, "G1"):
                mod.observe(*paths)

    def test_in_window_packet_rechecks_canonical_source_and_observation(self):
        with TemporaryDirectory() as temp, mock.patch.object(mod, "utc_now", new=lambda: START):
            paths = temp_inputs(Path(temp))
            view = mod.observe(*paths)
            changed = dict(view, authority_envelope=["STOP"])
            with self.assertRaisesRegex(mod.RegulationError, "G1"):
                mod.candidate_packet(changed, sample_case(), root=paths[0])
            grant = paths[0] / "contracts" / "s3" / GRANT.name
            grant.write_text(GRANT.read_text().replace("2026-11-13T12:00:00Z", "2026-11-12T12:00:00Z"))
            with self.assertRaisesRegex(mod.RegulationError, "stale"):
                mod.candidate_packet(view, sample_case(), root=paths[0])

    def test_expired_cli_writes_an_observation_without_any_decision(self):
        with TemporaryDirectory() as temp, mock.patch.object(mod, "utc_now", new=lambda: END):
            root, index, skills, awesome = temp_inputs(Path(temp))
            source, out = Path(temp) / "case.json", Path(temp) / "packet.json"
            source.write_text(json.dumps(sample_case()))
            args = ["--root", str(root), "--index-root", str(index),
                    "--skills-root", str(skills), "--awesome-root", str(awesome),
                    "--case", str(source), "--output", str(out)]
            errors = StringIO()
            with redirect_stderr(errors):
                self.assertEqual(mod.main(args), 0)
            self.assertEqual("", errors.getvalue())
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual("PENDING_REVIEW", report["disposition"])
            self.assertEqual("G1_EXPIRED", report["reason"])
            self.assertIn("next_review", report)
            for key in ("active_s1_work", "shared_current_constraint", "commitment_id",
                        "why_s1_s2_cannot_decide", "nonlocal_evidence_refs", "rollback_condition"):
                self.assertEqual(sample_case()[key], report[key])
            self.assertEqual(sample_case()["return_target"], report["observed_work_ref"])
            self.assertIsNone(report["owner"])
            self.assertEqual([], report["authority_envelope"])
            for key in ("s5_review", "chosen_option", "decision_ref", "options", "S1_application_ref"):
                self.assertNotIn(key, report)
            with redirect_stderr(errors):
                self.assertEqual(mod.main(args[:-1] + [str(source)]), 2)
            self.assertIn("save the report separately", errors.getvalue())
            self.assertEqual(sample_case(), json.loads(source.read_text(encoding="utf-8")))

    @mock.patch.object(mod, "utc_now", new=lambda: END)
    def test_only_a_specific_sourced_policy_question_routes_an_expired_case_to_s5(self):
        with TemporaryDirectory() as temp:
            paths = temp_inputs(Path(temp))
            view = mod.observe(*paths)
            case = sample_case()
            for reason in ("mandate_required", "policy_conflict"):
                with self.subTest(reason=reason):
                    case["s5_review"] = {
                        "reason": reason,
                        "question": "Who may reconcile these two publication commitments?",
                        "evidence_ref": case["nonlocal_evidence_refs"][0],
                    }
                    report = mod.candidate_packet(view, case, root=paths[0])
                    self.assertEqual("ROUTE_S5_POLICY", report["disposition"])
                    self.assertEqual(case["s5_review"], report["s5_review"])
                    self.assertEqual("G1_EXPIRED", report["reason"])
                    self.assertEqual([], report["authority_envelope"])
                    self.assertIsNone(report["owner"])
                    self.assertNotIn("options", report)
                    self.assertNotIn("decision_ref", report)
                    self.assertNotIn("S1_application_ref", report)

    @mock.patch.object(mod, "utc_now", new=lambda: END)
    def test_incomplete_or_unrelated_escalation_keeps_the_case_under_observation(self):
        with TemporaryDirectory() as temp:
            paths = temp_inputs(Path(temp))
            view = mod.observe(*paths)
            case = sample_case()
            question = {"reason": "policy_conflict", "question": "Which rule applies?",
                        "evidence_ref": case["nonlocal_evidence_refs"][0]}
            for supplied in (None, True, {}, dict(question, reason="expired"),
                             dict(question, question=" "), dict(question, approved=True),
                             dict(question, evidence_ref="https://github.com/opensiro/vsm-harness-index/issues/9")):
                with self.subTest(supplied=supplied):
                    report = mod.candidate_packet(view, dict(case, s5_review=supplied), root=paths[0])
                    self.assertEqual("PENDING_REVIEW", report["disposition"])
                    self.assertIn("s5_review_error", report)
                    self.assertNotIn("s5_review", report)
                    self.assertNotIn("options", report)

    def test_expiry_report_does_not_replace_case_or_authority_checks(self):
        with TemporaryDirectory() as temp, mock.patch.object(mod, "utc_now", new=lambda: END):
            paths = temp_inputs(Path(temp))
            view = mod.observe(*paths)
            with self.assertRaisesRegex(mod.RegulationError, "multiple source refs"):
                mod.candidate_packet(view, dict(sample_case(), nonlocal_evidence_refs=[]), root=paths[0])
            grant = paths[0] / "contracts" / "s3" / GRANT.name
            grant.write_text(GRANT.read_text() * 2)
            with self.assertRaisesRegex(mod.RegulationError, "G1"):
                mod.candidate_packet(view, sample_case(), root=paths[0])

    def test_refresh_is_required_before_a_new_window_can_offer_options(self):
        with TemporaryDirectory() as temp:
            paths = temp_inputs(Path(temp))
            with mock.patch.object(mod, "utc_now", new=lambda: END):
                view = mod.observe(*paths)
            grant = paths[0] / "contracts" / "s3" / GRANT.name
            grant.write_text(GRANT.read_text().replace("2026-11-13T12:00:00Z", "2026-11-14T12:00:00Z"))
            with mock.patch.object(mod, "utc_now", new=lambda: END):
                with self.assertRaisesRegex(mod.RegulationError, "stale"):
                    mod.candidate_packet(view, sample_case(), root=paths[0])
                with self.assertRaisesRegex(mod.RegulationError, "refresh"):
                    mod.candidate_packet(mod.observe(*paths), dict(sample_case(), s5_review={}), root=paths[0])

    def test_local_work_stays_s1(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        obj = mod.candidate_packet(view, {"schema_version": 1, "kind": "local_s1_repair"})
        self.assertEqual("ROUTE_LOCAL_S1", obj["disposition"])
        self.assertNotIn("options", obj)

    def test_contract_selection_is_s5_not_s3(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        obj = mod.candidate_packet(view, {"schema_version": 1, "kind": "s5_contract_selection"})
        self.assertEqual("ROUTE_S5_POLICY", obj["disposition"])
        self.assertNotIn("options", obj)

    @mock.patch.object(mod, "utc_now", new=lambda: START)
    def test_one_affected_s1_can_receive_truly_nonlocal_regulation(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        case = sample_case()
        case["active_s1_work"] = case["active_s1_work"][1:]
        packet = mod.candidate_packet(view, case)
        self.assertEqual("UNADMITTED_G1_HUMAN_OPTION_PACKET", packet["disposition"])
        self.assertEqual(1, len(packet["candidate_current_view"]))

    def test_no_named_current_s1_work_cannot_qualify(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        case = sample_case()
        case["active_s1_work"] = []
        with self.assertRaisesRegex(mod.RegulationError, "at least one"):
            mod.candidate_packet(view, case)

    def test_nonlocal_authority_requires_distinct_s1_source_evidence(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        case = sample_case()
        case["active_s1_work"] = case["active_s1_work"][1:]
        case["nonlocal_evidence_refs"] = [
            "https://github.com/opensiro/awesome-vsm-harness/issues/7",
            "https://github.com/opensiro/awesome-vsm-harness/issues/5",
        ]
        with self.assertRaisesRegex(mod.RegulationError, "across two S1 domains"):
            mod.candidate_packet(view, case)

    def test_only_the_owning_repository_counts_as_a_source_domain(self):
        for at in (START, END):
            with TemporaryDirectory() as temp, mock.patch.object(mod, "utc_now", new=lambda: at):
                paths = temp_inputs(Path(temp))
                view = mod.observe(*paths)
                case = sample_case()
                index, awesome = case["nonlocal_evidence_refs"]
                if at == END:
                    case["s5_review"] = {"reason": "policy_conflict", "question": "Which rule applies?",
                                         "evidence_ref": awesome}
                for suffix in ("blob/main/archive/opensiro/vsm-harness-index/example.md",
                               "issues/8?source=" + index, "issues/9#" + index):
                    with self.subTest(at=at, suffix=suffix):
                        case["nonlocal_evidence_refs"] = [
                            awesome, "https://github.com/opensiro/awesome-vsm-harness/" + suffix]
                        with self.assertRaisesRegex(mod.RegulationError, "across two S1 domains"):
                            mod.candidate_packet(view, case, root=paths[0])

    def test_later_case_edits_do_not_rewrite_earlier_observations_or_options(self):
        for at in (START, END):
            with self.subTest(at=at), TemporaryDirectory() as temp, mock.patch.object(
                    mod, "utc_now", new=lambda: at):
                paths = temp_inputs(Path(temp), index_method="0.3.6")
                view = mod.observe(*paths)
                case = sample_case()
                first = mod.candidate_packet(view, case, root=paths[0])
                self.assertEqual(sample_case(), case)
                snapshot = json.dumps(first, sort_keys=True)
                if at == END:
                    self.assertEqual("0.2.4", first["selected_profile"])
                    self.assertEqual("0.3.7", first["selected_methodology"])
                    self.assertEqual({"profile": "0.2.4", "methodology": "0.3.6"},
                                     first["index_active_contract"])
                case["active_s1_work"][0]["commitment"] = "Updated commitment"
                case["nonlocal_evidence_refs"].append("https://github.com/opensiro/vsm-harness-index/issues/9")
                second = mod.candidate_packet(view, case, root=paths[0])
                self.assertIn("Updated commitment", json.dumps(second))
                view["index_active_contract"]["methodology"] = "0.3.7"
                self.assertEqual(snapshot, json.dumps(first, sort_keys=True))

    def test_no_unapproved_owner_packet(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        case = sample_case()
        case["requires_owner_confirmation"] = False
        with self.assertRaisesRegex(mod.RegulationError, "pre-approve"):
            mod.candidate_packet(view, case)

    def test_no_unscoped_return(self):
        with TemporaryDirectory() as temp:
            view = mod.observe(*temp_inputs(Path(temp)))
        case = sample_case()
        case["return_target"] = "https://github.com/opensiro/vsm-harness-skills/issues/49"
        with self.assertRaisesRegex(mod.RegulationError, "target a current named"):
            mod.candidate_packet(view, case)


if __name__ == "__main__":
    unittest.main()
