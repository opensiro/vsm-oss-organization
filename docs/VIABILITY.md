# Maintaining viability in OpenSiro VSM OSS

**Can each domain still deliver its next agreed outcome, and how would we know?**
The [OpenSiro VSM Harness OSS organization](ORGANIZATION.md#viability-criterion)
is viable when its four S1 domains can keep producing evidence-backed knowledge
and attributable improvements to external OSS as conditions change. Each
domain handles what it can locally and returns unresolved decisions to the
appropriate authority.

Use this guide at a handoff, when a dependency changes, when work stalls or
resumes, and after a repair. Start with one commitment. A quiet repository or
an empty [schedule](../TODO.md) alone gives no verdict on viability.

## Check what must keep working

Read the [owning domain's contract](../contracts/s1/domain-contracts.md) and
the exact issue, PR or record. Before the next handoff, check that a contributor
can recover the last verified result, reach the decision owner and run the
next check with the available tools, permissions and capacity. A missing
prerequisite can put a commitment at risk even while the last build is green.

| S1 outcome to preserve | Signal worth checking | What the owner can verify |
| --- | --- | --- |
| **Index** keeps assessments reproducible | A generated view disagrees with a pinned assessment | Rebuild from the canonical corpus. Check provenance and compare the affected view with its source. |
| **Skills** keeps the selected procedure usable | A validator rejects an example that should still work under the selected contract | Reproduce against the selected release. Test the repair with both a valid example and an invalid one. |
| **Awesome** keeps curation traceable to Index | A representative entry points to a retired assessment | Check the canonical relationship, correct or retire the entry and rerun Index consistency checks. |
| **Upstream Contributions** tracks external outcomes accurately | A maintainer's decision conflicts with the reported PR state | Compare the original PR with the verified fork's `opensiro/meta` record. Keep rejection, pending review and acceptance distinct. |

Use [`status`](AGENT_CONTROL_PLANE.md#maintainer-commands) for selected work,
[`snapshot`](OSS_SNAPSHOT.md) for revisions and compatibility, and
`upstream status` for contribution state. These are read-only starting points.
Check the source behind a [metric](METRICS.md) before acting. Missing or stale
evidence leaves the outcome unverified. Compare what Index actually uses
with the [selected contract](../UPSTREAM_CONTRACT.json). A newer Skills
release alone is no reason to switch.

## Keep the decision close to the work

1. **Check the impact.** Name the affected output and the next step at risk.
   Compare the observed result with the owner's acceptance criteria. If the
   criteria and prerequisites still hold, continue within scope.
2. **Recover locally where possible.** Apply [S1 admission and recovery](../contracts/s1/task-admission-recovery.md).
   Repair within the delegated scope, preserve frozen inputs and repeat the
   failed check. If evidence or authority runs out, pause the affected action
   and identify the particular decision that remains open.
3. **Route only that decision.** Use the table below. Identify who can decide,
   which work should receive the answer and how that owner will test its effect.
   Other independently admitted work can continue.
4. **Check the next operation.** Return the decision to the affected owner.
   Verify what changed or was deliberately preserved. If the same failure
   recurs, revisit the cause and the scope of the decision.

| Unresolved question | VSM route and decision owner | Evidence to look for afterwards |
| --- | --- | --- |
| Do two valid local changes keep undoing each other? | [S2 coordination](ROADMAP.md#m4--cross-s1-coordination). Affected owners identify the interference and seek an authorized handoff rule, such as a stable Index revision for Awesome. | The next handoff uses the agreed revision and avoids the repeated rework. |
| Which present commitments can the organization sustain with shared capacity? | [S3 current control](../contracts/s3/current-control.md). An authorized holder weighs the actual trade-off beyond local repair or coordination. | The named S1 acknowledges, applies or challenges a bounded decision. Check the subsequent output and any limit's expiry. |
| Could routine reporting hide a material discrepancy? | [S3* complementary audit](../contracts/s3star/audit.md). A sufficiently independent auditor tests the claim against complementary primary evidence. | The auditor gives `PASS`, `FINDING` or `INSUFFICIENT`. Trace material findings to a responsible owner and verify their disposition. |
| Will a sustained external change make the current approach untenable? | [S4 adaptation](ROADMAP.md#m5--external-adaptation). The adaptation owner compares options with S3's present constraints and revises the proposal accordingly. | The affected S1 tests an authorized change. Return the result to the adaptation owner to retain, revise or withdraw it. |
| Would the response change purpose, membership, ultimate policy or delegation? | [S5 identity and policy](../contracts/s5/parent-boundary.md). Apply existing policy first. Send only unresolved reserved choices to the [legitimate parent](../contracts/s5/parent-authority.md). | The returned policy governs a subsequent decision in the affected domain. |

**Check authority before acting.** Autonomous S2 and S4 remain
[construction targets](ROADMAP.md).
The [G1 grant](../contracts/s3/parent-assisted-g1.md) expired on 13 November
2026. The [D1-A grant](../contracts/s3/autonomous-d1a.json) confers no
authority while marked `PENDING_S5_PUBLIC_ATTESTATION`. Neither covers
Upstream. For a decision without an effective mandate, stop at evidence and
options.

**Balance current work and future capability (S3 ↔ S4).** Suppose upstream
projects start retiring a test interface. One broken test can stay with S1.
If the change threatens many future contributions, compare maintaining an
adapter with moving to the replacement. Current capacity might limit a trial
to one project. After an authorized trial, use native test results and
maintenance effort to reconsider both the approach and the capacity needed.

If normal handling would miss a material threat or opportunity, use the
[exceptional signalling route](CONTROL_PLANE.md#escalation-and-algedonic-boundary)
to reach an authority able to respond. State the consequence and when a
decision matters. A `BLOCKED` label alone supplies neither signal nor authority.

## Verify recovery in subsequent work

When a handoff needs a note, use the existing issue, PR or domain record.

~~~text
Outcome at risk       <owner and public work link>
Observed change       <expected vs observed, source revision and time>
Decision              <who decided under which right, or what remains open>
Return to operations  <affected work, action or reason to preserve it>
Follow-up             <next result and evidence, or who rechecks on what event>
~~~

Use only public evidence in public notes. Omit private identifiers, links,
logs and conclusions that depend on them. If public sources are insufficient,
state the gap. Respect the [Upstream publication and record boundaries](../CONTRIBUTOR_START.md#routing-rule).
This guide adds no posting permission, scheduler, reporting requirement or
autonomy assessment.

An S1 run can end in `CLOSED_CHANGE` or `CLOSED_NO_CHANGE` while the effect on
a consumer is still unknown. Keep that distinction visible. `ESCALATED` and
`NON_ADMITTED` identify where work stopped. A published PR alone cannot
demonstrate recovery.

## Two examples from public records

- **Local recovery.** In [Index batch 3372](../records/s1/runs/2026-11-19-index-batch-3372.json),
  generated views and concurrent changes caused CI failures. The contributor
  refreshed the base, regenerated the views and verified the accepted artifacts
  on `main` while preserving the frozen inputs. The batch resumed within Index.
- **Shared contract continuity.** [Organization PR 317](https://github.com/opensiro/vsm-oss-organization/pull/317)
  reconciled the selected Methodology with the version already active in Index.
  The [post-merge check](https://github.com/opensiro/vsm-oss-organization/actions/runs/42484845239)
  verified compatibility. The [later Index run](../records/s1/runs/2026-11-19-index-batch-3372.json)
  shows that the domain used that version in practice. Neither record
  establishes a new S3 decision or revises historical assessments.
