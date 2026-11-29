---
name: lean-cleanup
description: Clean up a Lean library after proof development, typically at the end of a multi-agent campaign and before release or expensive kernel replays. Removes dead code, runs measured performance work, merges duplicate helpers, and fixes naming, docstrings and lint, in that order, against a recorded baseline, while keeping frozen files, public statements and axioms unchanged. Use when the proofs are done and the code needs to be faster, smaller or reviewable.
---

# Clean up a Lean library after proving

Cleanup changes proofs and organization, never mathematics. Its work is
spread over other skills; this skill fixes the order, the invariants and the
evidence. Repository rules override it.

## When to clean up

Clean up once the targets are proved, or at a milestone where the code will
stay stable for a while. Do it before expensive verification such as kernel
replays, comparator runs or a final audit: cleanup changes proofs, so
evidence gathered earlier would have to be redone. Do it before a release
export, so the public tree and the development tree keep the same proofs.

Agree the goal with the owner first: build time (for example to make CI
practical), readability for reviewers, or a release. The goal decides which
passes run and how far.

## Invariants

Every pass must keep these, and the final check verifies them:

- **Frozen files are byte-identical.** Run the frozen-anchor check; workers
  never edit frozen files or the manifest.
- **Public statements are unchanged.** Snapshot the type of every public
  declaration before cleanup and compare after it, by elaboration, not by
  text (`example : type_of% A = type_of% B := rfl`, as in
  `lean-orchestrator/references/proof-iteration.md`), through a recorded
  rename map where a pass renames declarations. Landed graph exports must
  still match their Lean targets.
- **Identity names are fixed.** Never rename or move frozen exports, registered
  provider exports or graph exports in a cleanup; such a change needs a graph
  amendment or a successor version under the project's statement process.
- **Axioms are unchanged:** the anchors depend only on the axioms they did
  before, and no `sorry`, `axiom`, `native_decide` or other banned construct
  appears.
- **The build is not slower** overall than the baseline.

A change that would alter a public statement is not cleanup. Report it, and
route it through the project's statement process.

## Procedure

1. **Baseline.** Record, at one commit:
   - a [`lean-elaboration-test`](../lean-elaboration-test/SKILL.md) report:
     clean project-only rebuild time and CPU, slowest modules, profiles of the
     worst files;
   - an inventory of `maxHeartbeats`, `synthInstance.maxHeartbeats` and
     `maxRecDepth` overrides, with their values and whether each carries a
     comment;
   - the public-declaration type snapshot and the anchors' axiom report;
   - unused declarations (see step 2);
   - if kernel-replay memory is a concern, the proof-term sizes of the
     largest project declarations compared with the imported environment.
   Propose a ranked scope from it and agree it with the owner.
2. **Dead code.** Compute what is used from the dependency closure of the
   anchors, their registered providers and every landed Lean target, by
   elaboration rather than text search. Do not remove declared API (simp,
   ext and access lemmas kept for reuse), regression fixtures, or anything
   the repository marks as kept. A graph node's export needs a recorded
   disposition in the graph before it is removed. Removing dead code first
   avoids tuning code that will be deleted.
3. **Performance.** Follow [`lean-elaboration`](../lean-elaboration/SKILL.md)
   on the measured hot spots and the largest overrides only. A/B every change.
   Lower an override only to a value that still leaves a clear margin, for
   example at least twice the lowest limit that passed; remove it if the
   default suffices.
4. **Duplicates and private helpers.** Merge copies of the same argument into
   one canonical home and promote private helpers that several modules
   re-derived, following
   [reusable modules](../lean-project-architecture/references/reusable-modules.md).
   Confirm each candidate line by line before merging: similarity alone is a
   weak signal, and `lean-elaboration` records most structural dedups from
   similarity audits failing that check. Batch public moves with their caller
   updates.
5. **Naming, docstrings and lint.** Follow
   [`lean-naming-style`](../lean-naming-style/SKILL.md) and the
   [cleanup checklist](../lean-project-architecture/references/project-architecture.md#cleanup-checklist).
   Give every instance an explicit unique name. Docstrings cite paper theorem
   numbers and labels, not campaign IDs. Batch public renames, outside the
   fixed identity names, and record them in the rename map.
6. **Re-verify.** After each pass, build the changed modules and their
   consumers and compare the statement snapshot. At the end: a fresh build,
   the frozen-anchor check, the axiom report, a new `lean-elaboration-test`
   report compared with the baseline, and the repository's landing checks,
   including its kernel replay gate.
7. **Independent review.** A reviewer who did not do the cleanup reads the
   whole diff for changed meaning: altered binders or hypotheses, a weakened
   helper behind an unchanged export, touched frozen files, or new banned
   constructs.

The cleanup branch then lands once, through the repository's landing checks.
Run the full replays and comparators once, after it has landed.

## Delegation

Do each pass on its own branch or worktree, merged into one cleanup branch,
with one intervention per commit, as `lean-elaboration` requires, so a
regression can be reverted alone. Give
workers disjoint module sets and the invariants verbatim. A worker reports
opportunities outside its assigned modules instead of acting on them; the
orchestrator decides whether to add a round. Merging into the campaign branch
and pushing follow the repository's landing rules and the owner's
authorization.

## Report

State the goal and scope; the baseline and final measurements side by side
(wall time, CPU, slowest modules, override counts); what changed per module;
the invariant checks with their output; the review result; and the
opportunities left for a later round.
