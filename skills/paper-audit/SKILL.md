---
name: paper-audit
description: Audit the mathematics of a paper, section, theorem, proof outline or notes and return a read-only report. Freezes the exact version, checks every dependency backwards from each conclusion, verifies cited results against their PDFs, uses fresh-context reviewers, has each serious finding challenged, and states what remains open. Use for checking one step or citation, auditing a result with its dependencies, or auditing a whole paper. It never edits the work.
---

# Audit mathematical work

An audit asks whether the selected mathematics holds at an exact version, and
on what evidence. Its output is a report. It does not repair, rewrite or
polish the work.

The checks are those of Scott Armstrong and Amélie Loher's
`math-paper-campaign`, separated from its drafting and polishing stages. See
[Attribution](#attribution).

## An audit is a read-only report

Do not edit the manuscript, its sources, bibliography, figures or records, and
do not commit, branch, stash or post anything. You may read, compile into a
temporary directory, run checks, use reviewers, and download cited papers into
a working directory outside the audited repository. Write the report where the
user asks.

If the user names no location, answer a one-step check in the reply. For a
larger audit, create a new working directory next to the audited repository
(or next to the audited file when it is not in a repository), named
`<repository or file name>-audit-<date>-<target>`, for example
`../mypaper-audit-2026-11-29-thm-3-2/`. State its path when you start, and put
the report, packets, downloaded sources and reviewer outputs there. Never
reuse or overwrite an existing directory.

Each finding carries the smallest proposed repair. Apply repairs only when the
user asks for that separately. Changed arguments, and every result that
depends on them, then need a new audit; the earlier report does not cover
them.

## What to audit

Match the work to the request:

- **One step.** A single inference, citation or short proof. Do steps 1, 3
  and 4 below for that item only, without reviewers: skip the adversarial
  review in the reverse dependency check and the challenge of step 6. Report
  `HOLDS`, `FAILS` or `UNRESOLVED` with the evidence, and label a `FAILS`
  as unchallenged. A single step check does not give a result the `AUDITED`
  status, because no independent reviewer was involved.
- **One result.** A theorem with everything it depends on, a section, or a
  proof outline. Do all of steps 1–8, with a fresh reviewer for each
  load-bearing result in the closure.
- **A whole paper.** Steps 1–8 for every principal result, then the
  [global sweep](references/audit-checks.md#global-sweep).

If the user asks for a result to be audited, or wants a verdict they will rely
on, treat it as at least "one result", even when it is a short theorem.

## Procedure

1. **Freeze the input.** Record the exact version (commit, file hash, arXiv
   version or PDF hash) and quote the selected statements. Quote the text you
   rely on in every finding, so it can be found again in that version.
2. **Map the dependencies.** Work backwards from each selected conclusion to
   its inputs: results proved in the work, results cited from the literature,
   and elementary steps. List every load-bearing edge.
3. **Check each edge** with the [mathematical checks](references/audit-checks.md#mathematical-checks)
   and the [reverse dependency check](references/audit-checks.md#reverse-dependency-check),
   to the [depth of checking](references/audit-checks.md#depth-of-checking):
   rederive each load-bearing inference, recompute each nontrivial
   calculation, and test endpoint and degenerate cases. Check the proof chain
   of each selected result line by line; routine side steps may be sampled,
   with the unsampled ones listed as not checked. Record every step in the
   step table and every constant of a selected result in the
   [constants ledger](references/audit-checks.md#constants-ledger).
4. **Check cited results at the source.** Obtain the PDF of every paper whose
   result a selected argument uses, and follow the
   [citation checks](references/audit-checks.md#citation-checks). Audit the
   cited proof where the argument depends on it beyond what the source states.
5. **Use independent reviewers.** Give each load-bearing result to a reviewer
   in a fresh context, following the [reviewer rules](references/audit-checks.md#reviewers).
   Give the least certain edges a separate adversarial review.
6. **Challenge serious findings.** A blocker or major finding is `PROPOSED`
   until a second fresh reviewer has tried to refute it against the actual
   text. It then becomes `CONFIRMED` or `WITHDRAWN`. Report a finding that
   could not be challenged as uncertain. Minor findings need no challenge.
7. **Keep one findings table** in the [record format](references/audit-checks.md#records),
   with stable IDs across review rounds.
8. **Report** as in [the report](references/audit-checks.md#report): start
   with the statuses of the selected results, and state honestly what remains
   open or unexamined.

## Statuses

In a one-result or whole-paper audit, each selected result and each result
in its dependency closure gets one status:

- `AUDITED`: every load-bearing step is `VERIFIED` or `REPAIRED` in the step
  table, and the result passed independent review;
- `QUOTED`: an exact external result whose source and specialisation were
  checked;
- `OPEN`: some required edge is unresolved or unchecked, including a cited
  result whose source is missing or whose citation record is not `QUOTED`;
- `FAILED`: a confirmed finding shows the result is false, or a step is
  wrong beyond repair within its stated hypotheses.

A confirmed finding that the result is false, or that a step is wrong and
cannot be repaired within the stated hypotheses, makes it `FAILED`. A
confirmed gap, a missing argument, or a blocker or major finding that is
still `PROPOSED` makes it `OPEN`. Minor findings alone do not prevent
`AUDITED`, and neither do unsampled routine side steps off the proof chain,
which the report lists under its limitations.

Only `AUDITED` and `QUOTED` results may support another result's `AUDITED`
status. Do not say the work passes while a selected result is `OPEN`.
Compilation, clear prose or a successful Lean build never upgrades a status.
A plausible strategy or a review report is not a proof.

## Lean declarations

If exact Lean declarations accompany the mathematics, use
`lean-statement-audit` to compare them with the source, and report how they
correspond to the source separately from whether they are proved. For a paper
describing a formal development, check its
[correspondence table](references/audit-checks.md#formal-correspondence).
When frozen Lean anchors exist, `build-proof-dependency-graph` can map the
source dependencies of a large audit; keep its database outside the audited
repository. Formal evidence supports the audit; the paper's own proofs must
still be read.

## Delegation

Reviewers return findings; the coordinating agent alone writes the report.
Give each reviewer a frozen version, a bounded question, the exact inputs, a
separate location for its notes outside the audited repository, and the
finding format. Choose reviewer
models according to the installation's policy; a fresh context with exact
inputs matters most. Read each returned finding against the text it cites
before recording it. Launch reviewers as described in
[dispatching reviewers](references/audit-checks.md#dispatching-reviewers).

## Attribution

Adapted from the `math-paper-campaign` skill in
[amelieloher/math-paper-skills](https://github.com/amelieloher/math-paper-skills)
(revision `4ec9c7bf76f0bdf931a00134cefe1f8ab7548e02`) by Scott Armstrong
and Amélie Loher, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: its
mathematical contract, reverse viability audit, reviewer rules, citation
phase, review records, final audit and formalization correspondence were
restated as a read-only audit; checks of cited proofs, challenges of
findings, a depth-of-checking standard, a step table, a constants ledger and
reviewer dispatch were added; the drafting, polishing and typesetting stages
were removed.
