# Documentation

Long-form repository documentation lives under `docs/`. Root-level files are reserved for public/bootstrap entry points, standard repository files, machine-readable contracts, and compatibility pointers.

## Canonical documentation

- [`ECOSYSTEM.md`](ECOSYSTEM.md) — cross-repository architecture and responsibility boundaries.
- [`ORGANIZATION.md`](ORGANIZATION.md) — viable-system identity and system boundary.
- [`CONTROL_PLANE.md`](CONTROL_PLANE.md) — operational authority, compatibility gates, and work lifecycle.
- [`AGENT_CONTROL_PLANE.md`](AGENT_CONTROL_PLANE.md) — maintainer-facing single-agent command interface that consumes those authority rules.
- [`OSS_SNAPSHOT.md`](OSS_SNAPSHOT.md) — on-demand, read-only `snapshot` command for checked six-repository Git-SHA manifests; no global SemVer or scheduled releases.
- [`UPSTREAM_OUTCOMES.md`](UPSTREAM_OUTCOMES.md) — `upstream outcomes` command protocol for source-first, agent-assisted external outcome verification; facts remain owned by Upstream.
- [`../prompts/intake-s3-current-control.md`](../prompts/intake-s3-current-control.md) — bounded S3 current-decision intake for the existing constructor; does not grant authority or establish a witness.
- [`ROADMAP.md`](ROADMAP.md) — OSM construction sequence and evidence narrative.
- [`METRICS.md`](METRICS.md) — public outcome/observability contract.
- [`AUTONOMOUS_WORK_REPORTING.md`](AUTONOMOUS_WORK_REPORTING.md) — autonomous-run reporting contract.
- [`ROUTING_CONFORMANCE.md`](ROUTING_CONFORMANCE.md) — bootstrap/routing conformance protocol.
- [`REPOSITORY_STANDARDS_ASSURANCE.md`](REPOSITORY_STANDARDS_ASSURANCE.md) — bounded read-only repository-standards probe and S3*/S3/S1 handoff boundaries (Organization #288; advisory drift is not new policy).
- [`reviews/2026-11-06-repository-standards-baseline.md`](reviews/2026-11-06-repository-standards-baseline.md) — dated six-repository README, structure and settings readback; preserves unknowns and owner decisions.
- [`CONTRIBUTOR_CONFORMANCE.md`](CONTRIBUTOR_CONFORMANCE.md) — fresh-contributor behavioral conformance.

## Root entry surfaces

The following intentionally remain at repository root:

- [`../README.md`](../README.md) — public human/AI handoff;
- [`../START_HERE.md`](../START_HERE.md) — canonical machine bootstrap;
- [`../TODO.md`](../TODO.md) — current-work scheduler;
- [`../CONTRIBUTOR_START.md`](../CONTRIBUTOR_START.md) — new/unclassified/cross-repository routing;
- [`../CONTRIBUTE_WITH_AI.md`](../CONTRIBUTE_WITH_AI.md) — human contribution handoff;
- [`../CONTRIBUTING.md`](../CONTRIBUTING.md) — GitHub-standard contribution entry;
- [`../UPSTREAM_CONTRACT.json`](../UPSTREAM_CONTRACT.json) — machine-readable upstream selection.

Root files with the same names as long-form documents are compatibility pointers only. Canonical edits belong under `docs/`.

## Archived / deprecated experiments

- [`../deprecated/independent-reviewer/README.md`](../deprecated/independent-reviewer/README.md) — inactive Independent Reviewer / Reviewer Batch proposals, exact-head snapshots and reinstatement boundary. Not a live PR or audit gate.
