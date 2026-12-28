# Repeating the assessment-first Upstream test

Use this supplement to the [Control Plane](AGENT_CONTROL_PLANE.md) for `test S1 function: upstream contributions`. The test traces a product hypothesis back to an accepted Index assessment. The operator may ask to repeat the method or resume a specific case.

[Organization #274](https://github.com/opensiro/vsm-oss-organization/issues/274#issuecomment-6420871211) admitted **Upstream Contributions** as the fourth S1 domain on 2026-10-26. The [applied decision](../records/s5/2026-10-26-upstream-domain-admission.md) records its limits. Both test routes are read-only and confer no write authority. The [current Upstream protocol](https://github.com/opensiro/upstream/blob/main/PROTOCOL.md) governs operational work.

## FRESH_INDEX_FIRST — repeat the method

Start with the [fresh-session prompt](../prompts/assessment-upstream-fresh-replay.md). Read [START_HERE](../START_HERE.md), [ECOSYSTEM](ECOSYSTEM.md) and the [command guide](AGENT_CONTROL_PLANE.md) for scope and permissions.

**Selection firewall.** Before recording a choice, exclude earlier conversations, prepared candidate lists, case receipts, fork histories, pilot results and target issue or PR searches from selection. If the context has already revealed a prior candidate or conclusion, mark the run `POTENTIALLY_CONTAMINATED` and disclose that limit. Instructions alone cannot establish an independent first attempt.

1. **Check the accepted source.** Pin the current [Index](https://github.com/opensiro/vsm-harness-index) default branch. At that commit verify an included standalone assessment (`status: included`) against the repository and `review_ref` in `data/catalog.psv`. Preserve the assessment's Profile and Methodology versions. Use the [current assessment procedure](https://github.com/opensiro/vsm-harness-skills) to interpret the function, decision owner and missing feedback. An empty grade alone gives no engineering reason to intervene.
2. **Record the choice.** Put a `selection_lock` in the operator-visible session before investigating the original project's issues or previous Upstream work. Keep the fields below together. Without evidence of the order, classify the origin as `INSUFFICIENT`. If no finding supports a candidate, return `NO_ELIGIBLE_ASSESSMENT_CANDIDATE`. Do not substitute an easy issue.
3. **Test native fit.** Now inspect the original project's current default branch and exact source revision, contributor policy, license, product plans and overlapping issues and PRs. Record `need`, `mechanism`, `counterfactual_value` and `scope` separately as `PASS`, `PENDING` or `FAIL`, each with evidence. Explain what would help users even if all VSM terminology were removed. Report missing evidence as `BLOCKED_EVIDENCE`.
4. **Specify a matched before/after comparison.** Record the unchanged product baseline, workload, control case, measurable threshold, preserved independent work, rollback condition and a plausible `NULL` result. If only a synthetic planner or helper was tested, report `BENEFIT_NOT_MEASURED` for the actual product. Keep an unperformed comparison at `NOT_TESTED`.
5. **Compare only after selection.** Check [prior experiments](https://github.com/opensiro/upstream-old/issues/56) and the [dated case receipt](reviews/2026-10-22-assessment-upstream-prior-case.md) when useful. Preserve the original choice even if the historical candidate looks easier. A different candidate or a supported negative result is valid.

### Selection record

| Field | Record before target investigation |
| --- | --- |
| `selected_index_sha`, `assessment_path`, `assessment_blob_sha` | Exact Index revision, relative file path and blob |
| `repository`, `review_ref` | Original repository and assessed revision from that same Index commit |
| `selected_function`, `finding_quote_or_source_anchor` | Function, decision owner and evidence motivating selection |
| `hypothesized_native_behavior`, `counterexample_or_null` | Product behavior to change and evidence that would falsify the hypothesis |
| `selection_time/source_order` | Time and ordered list of sources already consulted |

## CONTINUE_PINNED_CASE — resume a named case

Use this route only when the operator identifies an existing case. Confirm its full repository, issue or PR URL and original project. A bare number is ambiguous across the two Upstream repositories.

- The [historical contribution model](https://github.com/opensiro/upstream-old/blob/main/docs/ASSESSMENT_TO_IMPROVEMENT.md), [test procedure](https://github.com/opensiro/upstream-old/blob/main/docs/ASSESSMENT_DRIVEN_S1_TEST.md), [Upstream #6](https://github.com/opensiro/upstream-old/issues/6) and [prior pilot](https://github.com/opensiro/upstream-old/issues/61) belong to `opensiro/upstream-old`. Read the dated evidence as a snapshot. Retrieve the actual PR state, commits and CI from that owner.
- For current work, [Upstream](https://github.com/opensiro/upstream) routes the request. Check the original project's live source and policy and the [verified working fork's metadata](https://github.com/opensiro/upstream/blob/main/docs/FORK_METADATA.md) on `opensiro/meta` where present. Record gaps in coverage. Recheck the accepted Index evidence before any original-specific follow-up.
- Reuse the earlier measurements with their original limitations. Record what changed, current external review status and the next unresolved question. This route cannot establish independent rediscovery.

## Authority and report

The test stops before any fork, issue, push, publication, merge or other write. A generic `продолжай` supplies no permission for these actions. A separate operational request must satisfy the current actor, scope, stage, contributor policy and approval requirements at the owning source. The test leaves scheduling, grades and decision rights unchanged.

Return a short source-linked comparison. Record `origin_class` (`ASSESSMENT_DERIVED`, `ASSESSMENT_INFORMED`, `GENERAL_UPSTREAM` or `INSUFFICIENT`), `selection_lock`, `native_fit`, `baseline`, `intervention`, `after`, `execution_stage`, `effect_verdict`, `external_publication`, `maintainer_disposition`, `authority_used` and `human_interventions`. Mark each observation as `OBSERVED`, `PENDING`, `BLOCKED` or `NOT_TESTED` with its source.

A routing result establishes the observed sequence of decisions. A claim of end-to-end benefit also needs a measured change in native product behavior, an authorized upstream submission and actual maintainer feedback. An internal merge or successful CI alone leaves that outcome unproven.
