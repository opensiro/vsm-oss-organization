# Contribute to OpenSiro with AI

This is the human-facing contribution entry for the public OpenSiro VSM Harness ecosystem.

You do not need to reconstruct the repository architecture or learn every VSM/OSM control document before making a contribution. Give your AI agent the repository or idea you want to work on. The repository `README.md` is the common entry surface: an AI should follow its **I'm AI** route into the current public bootstrap and then follow the owning repository's contracts.

## I want to help, but I do not have a task yet

Give an AI agent with GitHub access:

```text
I want to contribute to OpenSiro.

Start from this repository:
https://github.com/opensiro/vsm-oss-organization

Treat its README.md as the common entry point and follow the "I'm AI" route.
Reconstruct the current public OpenSiro context from the canonical bootstrap it points to.

Find one appropriate currently tracked contribution, route it to the owning repository, and execute it through the normal review path.

Respect repository authority, task boundaries, admission rules, validation requirements, and source-of-truth boundaries.
Do not ask me to make routine implementation decisions that are already inside the delegated contribution boundary.

Return to me when:
- you have a reviewable result or pull request;
- genuine human input or authority is required; or
- the work cannot safely be admitted.
```

## I want to contribute to another OSS harness

Ask your agent for the outcome you want. If you have no project in mind, start with `upstream discover`. These requests follow the [Organization control plane](docs/AGENT_CONTROL_PLANE.md#external-upstream-contributions) and the [current Upstream protocol](https://github.com/opensiro/upstream/blob/main/PROTOCOL.md).

| Request | What to expect |
| --- | --- |
| `upstream discover` | Get a shortlist of useful improvements with source links, existing work and contribution requirements. Choose a project. |
| `upstream roadmap [OWNER/REPO]` | Investigate one project and prepare a plan, including reasons to proceed or stop. Implementation requires a separate request. |
| `upstream upgrade [OWNER/REPO]` | Work on one project through implementation, native tests and a review package. Without permission to post in the fork, the agent returns a read-only draft. |
| `upstream continue <harness>` | Resume from the verified working fork. Before a fork exists, supply the exact intake issue URL. |
| `upstream status` | Read the dated contribution history and check PR outcomes in the original projects. Missing evidence stays unknown. |

For a named project, check its accepted [Index assessment](https://github.com/opensiro/vsm-harness-index), current source and contribution rules first. A grade alone cannot justify a change. Several improvements can share one verified [working fork](https://github.com/opensiro-contributions). Its `opensiro/meta` branch holds the `.opensiro/` records. Code and native tests belong on product branches. Respect the owner's pause and stop instructions.

The agent must obtain separate, exact approval in the current conversation before publishing a fork Issue or review PR. A public action in the original project requires its own [publication consent](https://github.com/opensiro/upstream/blob/main/PROTOCOL.md#external-publication-consent). The original maintainers decide whether to accept the change.

The alias `contribute to other harnesses` also starts discovery. The agent will offer an optional scan of your public GitHub PR activity. Tracking is **off by default**. You can decline and continue. A scan needs your explicit username and opt-in. Ongoing monitoring also needs separate schedule approval.

**Returning to older work.** For a case that explicitly names [upstream-old](https://github.com/opensiro/upstream-old), the historical `upstream prepare` alias `prepare upstream contribution` refers to a [read-only preparation handoff](https://github.com/opensiro/upstream-old/blob/main/docs/CONTROL_PLANE_HANDOFF.md). It grants no write permission. The old [`batch upgrade` proposal](docs/BATCH_UPGRADE.md) is not a third active command. For a new bounded research batch, consult the current [Upstream command guide](https://github.com/opensiro/upstream#capability-first-upstream-upgrade).

## I have an idea

Give the agent your idea together with:

```text
I want to contribute this to OpenSiro:

<idea>

Start from:
https://github.com/opensiro/vsm-oss-organization

Treat README.md as the common entry point and follow its "I'm AI" route.
Determine which repository owns the outcome, preserve its source-of-truth boundary, and take the work through the normal contribution process.
```

## I want to work on a specific repository or issue

Give the agent the repository or issue URL together with:

```text
Work on this OpenSiro contribution:
<repository or issue URL>

Start from the target repository's README.md when available. Follow its "I'm AI" entry route and the current public bootstrap it identifies before acting.

Follow the current owning repository, issue, authority, evidence, validation, and review contracts. Keep unrelated work out of scope.
```

## What the AI should do for you

The AI should reconstruct current context, identify the owning repository and exact work contract, decide whether the work can be admitted, perform routine in-boundary research or implementation, validate the result, recover from ordinary local failures, and produce a reviewable result, no-change conclusion, or explicit escalation.

## What remains human-owned

You choose broad intent and provide the accounts, credentials, budget, or access you want the runtime to have. Decisions that are genuinely reserved for human/parent authority remain human-owned; connecting a tool or giving an agent GitHub access does not widen its organizational authority by itself.

For AI runtimes, [`START_HERE.md`](START_HERE.md) remains the canonical machine bootstrap after the README handoff. [`CONTRIBUTOR_START.md`](CONTRIBUTOR_START.md) owns detailed routing for new or unclassified work, while [`TODO.md`](TODO.md) selects already tracked current work.
