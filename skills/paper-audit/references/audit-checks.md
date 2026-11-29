# Audit checks and records

Adapted from `math-paper-campaign` (shared controls, Route A spine and reverse
viability audit, Route B citation phase, control artefacts and the
formalization reference) in
[amelieloher/math-paper-skills](https://github.com/amelieloher/math-paper-skills)
(revision `4ec9c7bf76f0bdf931a00134cefe1f8ab7548e02`) by Scott Armstrong and
Amélie Loher, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Restated for a read-only
audit; the cited-proof checks, finding challenges, depth of checking, step
table, constants ledger and reviewer dispatch are additions.

## Mathematical checks

For every selected statement and every load-bearing edge, check that nothing
differs between what is proved and what is claimed or used:

- hypotheses, conclusions, quantifier order and logical strength;
- spaces, boundary conditions, normalisations, signs, exponents, endpoints,
  thresholds and exceptional sets;
- constant dependencies, uniformities, measurability and probability status;
- whether each fact is proved in the work, quoted from a source, heuristic or
  open, and whether the text says so;
- the meaning of every symbol, definition and named result at each use.

Record every mismatch and check its direction, even when it looks like a
harmless weakening or simplification. Claiming less than is proved is
acceptable when the text says so; claiming more never is. Check
explanatory sentences and table entries as claims too: a false heuristic
sentence is a blocker, even when every formula is right.

## Depth of checking

Reading a proof and finding it plausible is not checking it. For each
load-bearing inference:

- **rederive it** from the stated inputs, writing out the intermediate steps
  the text omits;
- **recompute every nontrivial calculation**, by hand or with a computer
  algebra system, and record which; an identity, an integration by parts, a
  change of variables, an exponent count and a scaling argument all count;
- **test the edges:** endpoint values of parameters, degenerate and empty
  cases, and the smallest case of an induction;
- **check each invoked result's hypotheses** where it is used, including the
  ones the text leaves implicit.

Depth follows the role of the step:

- **Proof chain.** Every step on the chain from the inputs to each selected
  result, including the proofs of results in its dependency closure, is
  checked line by line.
- **Routine side steps.** Elementary steps off that chain, such as standard
  estimates used once, may be sampled. Record the sampling rule and the
  sampled steps, and list the others as not checked.

## Step table

For each checked result, record one row per load-bearing step:

| field | content |
|---|---|
| step | the result's label and a step locator with quoted anchor text |
| depth | line by line or sampled |
| method | rederived, recomputed (by hand or tool), edge cases tested, source checked |
| status | `VERIFIED`, `REPAIRED` (holds after a stated small repair that changes no claim), `GAP` or `WRONG` |
| finding | the finding ID for `REPAIRED`, `GAP` and `WRONG` |

A `GAP` or `WRONG` step makes the result `OPEN` or `FAILED` by the status
rules in the skill. A `REPAIRED` step still gets a minor finding with the
repair, since the text as written is not complete.

## Constants ledger

For each selected result, list every constant in its statement and every
constant its proof introduces on the chain:

| field | content |
|---|---|
| constant | symbol and where it first appears |
| may depend on | what the statement allows it to depend on |
| fixed at | the step where the proof chooses it, and what it actually depends on there |
| uniform in | parameters it must not depend on (scales, cutoffs, time, dimension) |
| status | consistent, or the finding ID |

Check in particular that no constant is chosen after a parameter it must not
depend on, and that constants carried through an induction or iteration stay
uniform in the iteration index.

## Reverse dependency check

Work backwards from each selected conclusion and verify that:

1. every load-bearing edge has a proof in the work or an exact external
   source;
2. quantifiers, spaces, constants, normalisations, boundary conditions and
   measurability agree across each edge;
3. no input is circular, or shaped like the desired conclusion;
4. an adaptation from another geometry, regime or notation tracks every
   change it makes;
5. the least certain edge has had an adversarial review.

For statements about one jointly chosen object, record the quantifier
structure and the order in which the objects are constructed, and check that
it is acyclic.

When a step needs investigation, keep it in a scratch note, outside the
audited repository, tied to one
finding: the statement, the exact question, the affected edge, and its effect
on the claim. End it with one outcome: the step holds, the claim must change,
the route is wrong, or the question stays open.

## Citation checks

Classify each nontrivial step as proved in the work, quoted exactly from the
literature, an elementary consequence with a complete visible argument, or
heuristic or open.

For every external input, obtain an authoritative source containing the exact
result, preferably the primary source when it supports the formulation used.
A bibliography entry, abstract, search snippet, indirect citation or memory of
a standard theorem is not verification. Never supply a source location that
you have not read. Record:

| field | content |
|---|---|
| use | the exact claim needed at the point of use |
| source | bibliography key, version and PDF hash or stable identifier |
| location | theorem, proposition or lemma number, and section or page |
| source statement | its hypotheses, quantifiers, normalisation and conclusion |
| transport | specialisation, notation translation, scaling, geometry or convention change |
| proof checked | yes, no, or not needed, with the reason |
| status | `CANDIDATE`, `QUOTED` or `FAILED` |

A record is `QUOTED` once the source has been read at the stated location,
its statement and the transport to the use have been checked, and its proof
has been checked where required. It is `FAILED` when the source does not give
the claim as used. Until then it is `CANDIDATE`.

Where a selected argument depends on the cited result in a nonstandard
setting, at an endpoint, or beyond what the source states explicitly, audit
the cited proof as well, with the same checks as a proof in the work. An adapted
published proof must be checked as an adaptation, with every change it makes,
not as a direct application. If the
work cites an earlier draft or a private note for a missing argument, treat
the step as unproved. A step hidden behind "standard", "well known", "clear"
or "similarly" without an exact source or visible argument is an open item.

## Reviewers

- Use a reviewer other than the author, in a fresh context, for every
  load-bearing result. Scale the review to the risk: a principal theorem
  needs a fresh review of its dependency closure; a routine short lemma does
  not need several reviewers.
- Give the reviewer the actual statement and proof at the frozen version,
  never a summary or the reasoning that produced them.
- Give it a bounded question, the exact inputs and the finding format below.
  Reviewers do not edit the work and do not invent follow-up tasks.
- A reviewer can be confidently wrong about a statement it reconstructed
  rather than read. Check each objection against the version it cites.
- When files change during the audit, reviewers name the snapshot they read,
  and locations are given by content, not only by line number.

Useful independent roles, run concurrently on read-only inputs:

- **contract reviewer:** checks each inference against the statements it
  relies on;
- **source reviewer:** checks citations, their hypotheses and translations;
- **architecture reviewer:** checks dependency order, circularity, unused
  hypotheses and redundant results;
- **challenger:** tries to refute each proposed blocker or major finding.

## Dispatching reviewers

### The packet

Prepare one directory per reviewer task, from an explicit file list:

- the frozen source of the work (TeX or PDF, with its hash) and the cited
  PDFs that the task's slice needs;
- a `REVIEW.md` brief naming the exact results or steps, the frozen version,
  the depth required (see [depth of checking](#depth-of-checking)), and the
  output format: step-table rows, constants-ledger rows and findings.

Leave out earlier reports, other reviewers' notes and verdicts, and change
summaries. Reviewers write their output outside the packet. Compare their
results only after every reviewer of the round has finished. Give a
challenger the finding and the quoted text it cites, not the first reviewer's
reasoning.

### How to launch

Use the least isolation that keeps the review independent:

1. **Subagents** in the coordinating session (for example Claude Code's agent
   tool or Codex subagents). They start from their prompt alone, but they can
   read the whole filesystem and run on the session's model family. Suitable
   for short checks.
2. **Separate command-line sessions**, for example `claude -p` or
   `codex exec` reading `REVIEW.md`, each in its own terminal or tmux
   session. Each is a new session, runs as long as a line-by-line check
   needs, and can use a different model family. Prefer this for load-bearing
   results, and use a different family from the first reviewer for each
   challenger.
3. **The isolated runner** of `lean-statement-audit`
   ([blind-review-runner](../../lean-statement-audit/references/blind-review-runner.md)),
   which mounts the packet read-only in a sandbox so that the reviewer sees
   nothing else. Use it when independence must be guaranteed, such as the
   challenge of a blocker.

Whatever the mechanism, start each reviewer in a fresh session with no
inherited conversation, and read its output only after it has finished.

### When the user asks for tmux workers without details

Before launching anything, ask once, with a proposal for each item:

- **session names:** propose `review00`, `review01`, … and check that no
  existing tmux session has those names;
- **number of concurrent reviewers:** propose one from the scope, for example
  two for one result and four for a whole paper, and the machine's load;
- **models:** check which command-line clients are installed, then propose a
  first-pass model and effort and a challenger from a different model family.

Start after the user confirms or changes the proposal.

## Records

Each finding records:

| field | content |
|---|---|
| ID | stable, kept across rounds |
| severity | blocker, major or minor |
| where | label or number at the frozen version, with the quoted text |
| finding | what is wrong, and which results it affects |
| evidence | the inference, counterexample, source passage or check |
| smallest repair | proposed, not applied |
| challenge | `PROPOSED`, `CONFIRMED` or `WITHDRAWN` with the challenger's reason; blank for minor findings |

Keep one finding table across review rounds. If the user later supplies a
repaired version, re-check every earlier blocker and major finding against it,
and re-audit the changed arguments and the results that depend on them.

For a one-result or whole-paper audit, also keep a statement table: one row per
selected result with its dependencies, its sources, its verdict and the
review that supports it.

## Global sweep

For a whole-paper audit, after the statement checks:

1. compare every theorem and definition with its uses, and recheck every
   dependency edge across the paper;
2. verify every external input and literature comparison against its
   citation record; each comparison must name a difference that can be
   checked mathematically;
3. look for duplicate or conflicting results, definitions and notation,
   unused hypotheses, unexplained symbols, and stale forward references;
4. check that the introduction and abstract claim no more than the body
   proves.

## Formal correspondence

When a paper describes a formal development, check its correspondence table,
pinned to one commit of the formalization. It should map every numbered
statement and display of the paper to the formal declarations, marked direct,
weakening, composition, cited or none. Check each direct entry with
`lean-statement-audit`; a weakening or composition entry must say exactly what
differs. The paper may claim less than the formal statement, never more.
Report correspondence and formal proof status separately.

## Report

Start with the selected results and their statuses. Then give:

- the exact versions reviewed, of the work and of each cited source;
- for each review, the reviewer's role, whether its context was fresh, and
  what it read;
- the findings table, with confirmed findings separated from uncertain ones;
- the step table and constants ledger, so that every `AUDITED` status can be
  traced to its verified steps;
- the citation records;
- the limitations, stated honestly: every argument, cited proof or source
  that remains open or was not examined.

Leave out praise, restated project context and speculative follow-up work. A
judgement on exposition never certifies mathematics, and a Lean build never
certifies a paper's proof.
