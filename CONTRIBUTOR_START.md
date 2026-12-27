# VSM Harness OSS contributor routing

This is the common **routing** entry point for new, unclassified, cross-repository, or authority-sensitive work inside the bounded OpenSiro VSM Harness OSS group.

For already tracked work, use [`TODO.md`](TODO.md), then return to the linked owning repository/issue. Canonical membership is the `Current in-scope public repositories:` block in [`README.md`](README.md).

The work-lifecycle ownership map is [`docs/CONTROL_PLANE.md`](docs/CONTROL_PLANE.md). Milestones plan destinations, issues own durable work contracts, `TODO.md` schedules current issues, and organizational contracts own admission/execution/escalation/closure. A maintainer driving this route through a single agent conversation can use [`docs/AGENT_CONTROL_PLANE.md`](docs/AGENT_CONTROL_PLANE.md) without changing those ownership rules.

## Routing rule

**Repository-local work stays in the repository that owns the relevant source of truth.**

Use `opensiro/vsm-oss-organization` for organization-wide contributor roles, authority boundaries, escalation, cross-repository coordination, shared current-work selection, milestone sequencing, or evolution of the shared contribution control plane.

When the request is to **change organizational code or its governing procedure**, follow [the organizational-code change protocol](docs/ORGANIZATIONAL_CODE_CHANGE_PROTOCOL.md) before editing. Classify the decisive right and source owner; routine local S1 repair does not become S5 just because an Organization-level document is involved.

Public repositories outside the declared scope are not governed by this routing contract merely because they live under `opensiro`.

For **current Upstream Contributions**, route to the [current Upstream protocol (fork-local since v0.13.0)](https://github.com/opensiro/upstream/blob/main/PROTOCOL.md), then the original harness and its verified matching [opensiro-contributions](https://github.com/opensiro-contributions) fork. The fork's separate `opensiro/meta` branch `.opensiro/` owns attention, independent improvement records and attributed events; code/native CI remain in target work branches. Upstream displays a derived aggregate and owns minimal pre-fork intake/coordination, not a second detailed ledger. No compulsory maintenance TTL. [Migration #2](https://github.com/opensiro/upstream/issues/2) owns historic transfer progress. Use [upstream-old](https://github.com/opensiro/upstream-old) for historical batch/PR/issue evidence (for example [old #56](https://github.com/opensiro/upstream-old/issues/56)). A bare `upstream upgrade` means selecting **one original harness**, completing its own qualified native implementation/tests and presenting the **review PR in its `opensiro-contributions` fork** with the exact proposed external title/body. Failed hypotheses and source-local CLA/PAUSE/missing-meta do not authorize switching to a different harness; exhaust safe ideas within the selected source or stop with a truthful blocker. Public fork-local PR creation and later external PR creation each need their own exact current-conversation owner approval; before fork-local consent, show the read-only compare and draft without claiming a PR exists. This does not create another VSM organization or current-work queue; keep Organization `TODO.md` as selector.

**Upstream publication handoff requirement:** the human-facing review packet and the proposed external PR AI-assisted disclosure must link the verified `opensiro-contributions` fork, product branch, exact implementation commit, existing fork-local review PR and pinned `.opensiro/` contribution record. Follow the [Upstream owner protocol](https://github.com/opensiro/upstream/blob/main/docs/UPGRADE_PR_REVIEW.md) and its validation; missing or mismatched links block new external publication. Never fabricate an uncreated review PR or retroactive human review of an already public historical PR. This routing reminder grants no additional public-write rights.

## Supported autonomous S1 entry

When the resolved work is one ordinary bounded operational contribution in exactly one S1 domain — Index, Skills, Awesome, or Upstream Contributions — use [`modes/s1-autonomous/README.md`](modes/s1-autonomous/README.md). Upstream's separate exact-stage external-write gates remain controlling.

```text
CONTRIBUTOR_START.md
        ↓
modes/s1-autonomous/README.md
        ↓
modes/s1-autonomous/RUN.md
        ↓
roles/S1.md + contracts/s1/*
        ↓
records/s1/runs/<record>
```

The mode does not widen authority, override an exact issue/frozen-artifact boundary, or establish `S1=A` by itself. Do not use it for genuinely cross-S1, normative, identity/ultimate-policy, security/credential, licensing, or protected-integration decisions.

## Autonomous work reporting

For substantial multi-step autonomous work, follow [`docs/AUTONOMOUS_WORK_REPORTING.md`](docs/AUTONOMOUS_WORK_REPORTING.md).

The owner-facing snapshot is:

```text
DONE
NOW
BLOCKED
NEXT
NEED YOU
```

When executing tracked work, `NOW`, `BLOCKED`, and `NEXT` should reconcile with `TODO.md`. Use `NEED YOU = none` when no real owner decision is required. This reporting contract **does not create a VSM function**, authority, scheduling truth, or autonomy state.

A `BLOCKED` scheduler/reporting state is not itself an algedonic signal.

## Parent-governed S5 entry

Any contributor may request admission to the existing parent-governed S5 process with:

```text
S5: рассмотреть <matter>
S5: consider <matter>
```

The canonical operating prompt is [`prompts/parent-control-plane.md`](prompts/parent-control-plane.md).

The prefix requests classification/routing; it does **not** transfer the unresolved S5 decisive right to the contributor. The process distinguishes:

- `S5_ADMITTED` — unresolved identity / ultimate-policy matter requiring the legitimate parent;
- `POLICY_ALREADY_GOVERNS` — existing returned parent policy determines the case;
- `NOT_S5` — the matter belongs to an already-delegated lower function;
- `INSUFFICIENT_AUTHORITY` — parent ownership cannot be reconstructed sufficiently.

The legitimate parent is defined by [`contracts/s5/parent-authority.md`](contracts/s5/parent-authority.md). Ordinary S1 work, **S3 current-control**, S3* audit, PR review, CI repair, or routine tool use must not be promoted into S5 merely because the matter is important.

S5 domain-fit and delegation choices belong to the [legitimate parent](contracts/s5/parent-authority.md), even if no S3 incident exists and a source-first `S3=C` assessment is `INSUFFICIENT`. A real present whole-system case is required to **exercise S3**, not necessarily to create **prospective S3 authority**. Neither a grade nor a workflow tool grants S5 authority. See [the governing S5 contract](contracts/s5/parent-boundary.md) and [failure review](docs/reviews/2026-10-14-s5-s3-assessment-gate-inversion.md).

## Routing conformance

Direct discoverability of the shared bootstrap/current-work/Organization route is checked mechanically. See [`docs/ROUTING_CONFORMANCE.md`](docs/ROUTING_CONFORMANCE.md) for the scoped oracle and blind-agent protocol.

## In-scope repository map

| Repository | Repository-local responsibility |
| --- | --- |
| `opensiro/vsm-harness-profile` | normative VSM Harness semantics |
| `opensiro/vsm-harness-skills` | assessment methodology, skills, validation tooling |
| `opensiro/vsm-harness-index` | evidence-backed assessments, catalog/provenance, generated views |
| `opensiro/awesome-vsm-harness` | curated downstream organizational examples |
| `opensiro/upstream` | third-party OSS improvements, authorized contributor-fork work, external PR lifecycle/maintenance and native functional evidence |
| `opensiro/vsm-oss-organization` | contributor roles, authority, escalation, cross-repository control, work selection, organizational evolution |

## Agent decision procedure

1. Existing tracked work → [`TODO.md`](TODO.md) → linked owner.
2. Otherwise identify the starting repository's local source-of-truth responsibility.
3. Local change → stay with that repository.
4. Ordinary bounded Index/Skills/Awesome/Upstream S1 contribution → [`modes/s1-autonomous/README.md`](modes/s1-autonomous/README.md), then its owning repository/issue and exact action gate.
5. Cross-repository authority/escalation/current-work/milestone/control-plane change → Organization.
6. Identity/ultimate-policy/system-boundary matter → parent-governed S5 admission above.

Public repositories such as `arctic-0`, `terminal-bench-vsm`, and `opensiro.com` remain outside this bounded system unless canonical scope is explicitly changed.
