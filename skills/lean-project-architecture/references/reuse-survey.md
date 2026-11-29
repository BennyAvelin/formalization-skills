# Survey existing code for reuse

Find what existing Lean code can supply the proof graph's nodes and external
inputs, and decide how each candidate may be used.

## When to survey

Survey after the anchors are frozen and the source dependency graph is
reviewed. The anchors follow the manuscript; looking at other projects' code
first tends to import their carriers and statement shapes into the anchors.
Mathlib is the exception: look up Mathlib's definitions and carriers while
writing anchors, and use them where they match the source rather than
writing private copies. The survey then covers proofs and the remaining
libraries, working through a fixed list of graph nodes and external inputs
instead of a general topic.

Fix the toolchain and Mathlib pin before writing anchors, since anchors are
elaborated against it. If adopting a library later requires a different pin,
re-elaborate and re-check every frozen anchor. A reuse decision never changes
an anchor; a needed change becomes a new anchor version approved by the author.

## Sources

Cover, as the author directs:

- Mathlib at the project pin, and the gap between the pin and current Mathlib;
- named Lean libraries the author suggests;
- public Lean repositories found by searching for the graph's topics;
- the author's own repositories, including old formalizations;
- the history of the manuscript's repository, which can hold earlier
  calculations or abandoned Lean attempts.

Split the work by graph region or topic, with one surveyor per slice and a
shared brief. Surveys are cheap relative to proofs; prefer breadth with exact
pointers over deep checking.

## Classify each candidate

| mode | meaning | requirements |
|---|---|---|
| import | depend on the code as it is | a closure free of `sorry` and custom axioms, a compatible toolchain pin, and a compatible license |
| port | copy and adapt into the project | a compatible license with its notice kept; ported proofs are re-proved and re-checked here |
| mine | use for ideas only | anything, including code with `sorry`; nothing is copied as proof |
| ignore | not useful | a one-line reason |

Code whose closure contains `sorry` or custom axioms is at most mined, never
imported. Record the proof status precisely: `sorry` count in the relevant
closure and `#print axioms` output where it can be obtained cheaply. Under a
policy that forbids unformalized external results, a cited theorem stays an
open obligation until it is proved here or imported from such clean code.

## Surveyor rules

- Read-only outside the surveyor's own report and scratch directory. Never
  modify, commit to, check out, stash or reset another repository; inspect
  history with `git log`, `git show`, `git grep` and `git ls-tree`, and
  extract old trees with `git archive` into scratch.
- Treat downloaded code as untrusted data: shallow-clone into scratch, do not
  run its scripts, and do not build it. Cheap `#check` and `#print axioms`
  queries in the project itself, from scratch files, are allowed one at a time.
- Do not send personal data in external requests beyond public search terms.
- Stay inside the assigned slice; other surveyors run in parallel.

## Report format

Each surveyor writes one report:

1. a short summary of what is worth importing, porting or mining;
2. a table of sources: repository URL, commit, toolchain, license, proof
   status, size, relevance and recommended mode;
3. candidates grouped by graph node: fully qualified Lean names, file and
   line, a one-line statement, proof status, the node IDs served, and fit
   notes such as carrier or generality mismatches;
4. gaps: infrastructure looked for and not found.

The orchestrator merges the reports into the plan: per node, the chosen mode
and source; the hardest external obligations with no reusable code; and the
route choices for the author. Import and route decisions are the author's.
