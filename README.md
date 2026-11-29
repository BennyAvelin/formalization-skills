# Formalization skills

My version of the skills I use for Lean formalization, including the campaign
dashboard I use to monitor the agents.

Twelve of the 13 Lean skills come from
[Scott Armstrong's collection](https://github.com/scottnarmstrong/LeanAutoformalizationSkills),
with my adaptations. The wider workflow also draws on skills developed by
Scott Armstrong and Amélie Loher; their
[mathematical paper skills](https://github.com/amelieloher/math-paper-skills)
are useful alongside these. This collection contains the 13 Lean skills,
`paper-audit` and `campaign-status-page`.

## What is included

- Project planning, statement review and freezing.
- Mathematical module boundaries, reusable APIs and focused imports.
- Proof dependency graphs, library search and proof writing.
- Multi-agent orchestration, review and integration.
- Cleanup after proving, elaboration measurements and performance work.
- Campaign monitoring: running workers, ready work, graph nodes, statements
  and questions for the owner.

[INDEX.md](INDEX.md) lists the individual skills. Each folder includes its
instructions, metadata and supporting scripts or references.

## Start a formalization

The skills hold the order of the phases and the points where the agent stops
for your decisions: pin the toolchain, write the anchors from the manuscript,
have them audited, approve and freeze them, build the dependency graph, then
survey existing code for reuse and plan. A kickoff prompt only supplies what
the skills cannot know:

```text
Use lean-orchestrator to start a Lean formalization of [manuscript file] in [source repository], in a new private repository, with targets [labels]. No external result may stay unformalized. For reuse, also search [libraries], my repositories and the source repository's history. Stop before proving.
```

The anchors come before the reuse survey so that the statements follow the
manuscript rather than the shapes of existing libraries; the
[reuse survey](skills/lean-project-architecture/references/reuse-survey.md)
then works through the graph's nodes.

## Start proving

Once the anchors are frozen and the graph is reviewed:

```text
You are the orchestrator of the Lean formalization campaign in this repository; follow lean-orchestrator, with workers as tmux workers, and keep a status page (campaign-status-page) where you ask me questions.
```

Before the first dispatch the agent proposes the landing branch, the worker
sessions and their number, and the models for proving, reviewing and seal
audits, and starts once you confirm. `lean-orchestrator` holds the rest:
Lean targets for the graph's nodes, worker launch flags, monitoring
check-ins and the steps that need your approval.

## Other tasks

```text
Use lean-statement-audit on the declarations in [directory] against [manuscript file].
Use lean-cleanup on this repository; the goal is [faster CI | a release | readability].
Use lean-public-release to prepare this repository for a public release; do not publish.
Use campaign-status-page to set up a status page for the campaign in this repository.
```

## Review and freeze the anchors

The [invented anchor-review example](examples/anchor-review.html) is a
self-contained page; download it and open it locally in a browser.
It brings complete Lean definitions and main statements together, with source
explanations, definition links, audit reports, comments and per-declaration
decisions. Exact source downloads and snapshot identities keep the reviewed
code identifiable. Saved decisions from a different snapshot are rejected.

Claude can present this packet as an artifact during planning. The
[anchor-review procedure](skills/lean-project-architecture/references/anchor-review-artifact.md)
explains the sequence: prepare exact declarations, obtain independent statement
review, get author approval of that version, freeze and manifest the anchors,
then build the detailed proof graph. The local viewer does not change campaign
files or certify proofs. Audit verdicts must name the current reviewed inputs.

Rebuild the example:

```sh
python3 skills/lean-project-architecture/scripts/build_anchor_review.py \
  --packet skills/lean-project-architecture/assets/anchor-review-example/packet.json \
  --source-root skills/lean-project-architecture/assets/anchor-review-example \
  --out examples/anchor-review.html
```

The example inputs are shipped with the architecture skill. They are invented
review snapshots, with unfinished theorem proofs, and contain no research data.

![Invented anchor-review page](examples/anchor-review.png)

## Organize the Lean library

[Organize proofs for reuse](skills/lean-project-architecture/references/reusable-modules.md)
connects module planning, worker ownership, API review and cleanup. General
mathematical results live below paper-specific arguments. Workers use shared
exports instead of duplicating helpers; reviewers check focused imports and
real consumers. The existing architecture, orchestrator, proof and naming
skills route to this guidance. No extra standalone skill is needed.

The guidance also covers [rebuild boundaries](skills/lean-project-architecture/references/module-system.md#rebuild-boundaries):
keep proof-only dependencies private, preserve stable public interfaces, and
batch public moves. A [small checked experiment](docs/REBUILD_EXPERIMENT.md)
shows where downstream rebuilds stop on Lean 4.33.1.

For a larger refactor, make a
[refactoring graph](skills/lean-project-architecture/references/refactoring-graph.md)
with explicit build targets. Complete change nodes bottom-up, compile each
node and its prerequisites, and leave consumers scheduled for later edits
until their turn. Deferred unchanged-consumer checks and final integration
are part of the same plan. A [small migration experiment](docs/REFACTOR_FRONTIER_EXPERIMENT.md)
checks this target-by-target workflow on Lean 4.33.1.

## Audit the paper first

[`paper-audit`](skills/paper-audit/SKILL.md) audits a paper, a section or one
theorem and its dependencies, and produces a read-only report. It freezes the
exact version, checks every dependency backwards from the conclusion, obtains
the cited papers and checks the results used (and their proofs where the
argument depends on them), and has a second fresh reviewer challenge each
major finding. Reviewers rederive each step of the proof chain and record it
in a step table, with a ledger of constants. Its checks are adapted from
Scott Armstrong and Amélie Loher's public `math-paper-campaign`, without the
drafting and polishing stages. For exact Lean declarations it routes to
`lean-statement-audit`.

```text
Use paper-audit to audit Theorem 3.2 and its dependencies in paper.tex.
```

```text
Use paper-audit to audit the entire manuscript.tex in this repository, with reviewers as tmux workers.
```

The agent then asks for the session names, the number of reviewers and the
models, with a proposal for each.

Without a location, the report goes to a new directory next to the audited
repository, and the agent states its path when it starts.

## Try the monitoring example

```sh
python3 scripts/build_monitoring_demo.py --out build/monitoring-demo
```

Open `build/monitoring-demo/index.html`. It shows an invented campaign,
with a graph you can click, worker status and a question to answer. It makes
no network requests. Downloading an answer file does not write to a running
campaign.

![Synthetic campaign dashboard](examples/monitoring-demo.png)

For a real campaign, read
[campaign-status-page](skills/campaign-status-page/SKILL.md) and configure
its paths and status meanings. Real exports should remain private until
their content has been reviewed. The hosted dashboard assets need their
host's SDK; the local viewer runs independently.

## Install

From this checkout, first inspect what would be installed:

```sh
python3 scripts/install_skills.py --agent codex --dry-run
python3 scripts/install_skills.py --agent claude --dry-run
```

Then run the command for the agent you want, without `--dry-run`. The
installer links complete folders and refuses to replace existing skills.
Use `--project /path/to/project` or `--dest /path/to/skill-directory` for an
isolated installation. If you already use the upstream collection, choose
one maintained installation rather than installing duplicate skill names.

For sharing with a team, copy whole skill folders and retain their resources
and license notices. A symlink into another machine's checkout is not portable.

## Check the collection

```sh
python3 scripts/verify_repository.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s skills/lean-project-architecture/tests
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s skills/campaign-status-page/tests
```

The Lean checkers and measurement helpers also have tests in their skill
folders. The collection contains instructions and helpers, not research
theorems or prebuilt Lean dependencies. No actual Lean build is needed to
check this collection's packaging.

## Attribution and license

The Lean skills are adapted and extended from
[LeanAutoformalizationSkills](https://github.com/scottnarmstrong/LeanAutoformalizationSkills),
copyright © 2026 Scott Armstrong, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). `paper-audit` is
adapted from `math-paper-campaign` in
[math-paper-skills](https://github.com/amelieloher/math-paper-skills) by
Scott Armstrong and Amélie Loher, also CC BY 4.0. The changes, `lean-cleanup`
and `campaign-status-page` are by Benny Avelin, also under CC BY 4.0; see
[LICENSE](LICENSE). Third-party MIT and
Apache material keeps its own notices; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [SOURCES.md](SOURCES.md).
