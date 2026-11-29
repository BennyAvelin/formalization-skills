# Develop, review, and integrate

Keep ordinary proof iteration separate from certification, within the target
repository's build, ownership, and integrity requirements. Changes to additional
campaign procedures must be adopted explicitly rather than silently bypassed.

- **Develop:** use a stable scratch Lake environment with separate source
  ownership and cached dependencies. Use available Lean diagnostics, goals,
  and tactic attempts, or narrow Lean/Lake checks. Send failures directly to
  the owning writer. Routine edits and failed tactics need no closure manifest,
  release packet, full snapshot, or independent runner review unless an
  applicable project rule requires one. Protect frozen declarations and
  accepted sources. Scratch work has no certification status or proof count.
- **Review:** once a bounded result and its real importing consumer work,
  freeze the completed packet for independent review. Check exact source
  fidelity, expanded binders and definitions, shared witnesses and constants,
  actual predecessor consumption, the complete conclusion, and axiom closure.
  If reviewed inputs change, invalidate the affected evidence and review the
  successor. Retain earlier attempts without duplicating unchanged context.
- **Integrate:** use one controlled landing and the required integration checks.
  Record a concise closure manifest linking exact input identities, commands,
  complete logs and results, independent review, axiom evidence, and the
  node/root status transition. That manifest organizes the obligations; it
  does not replace any of them or promote a helper to a proved source node.

For shared interfaces or a reuse cleanup, apply
[the module and API review](../../lean-project-architecture/references/reusable-modules.md).
Use the existing handoff to record canonical homes, exports and consumers.
Distinguish a private proof edit from a public API move. Keep shared
foundations stable while workers iterate, batch public changes and migrations,
and let Lake reuse unchanged public module outputs. Run focused checks during
development and the required affected builds and audits before integration;
cache reuse does not renew an audit of changed implementation bytes.
For a structural migration, use the
[refactoring graph](../../lean-project-architecture/references/refactoring-graph.md)
to distinguish locally checked change nodes from deferred consumers and final
acceptance. Build only ready targets and their actual prerequisites during
iteration. Stage a producer and its soon-to-be-migrated consumer together when
review requires both, and retain all mandatory landing checks for the batch.
A successful proof still needs organization review: avoid duplicate helpers,
imports from the final assembly into general infrastructure, and APIs usable
only with the original proof's local context.

Prefer a reusable validation driver to manually assembled runner packets when
repeated checks justify it. Reuse successful evidence only while all relevant
source, dependency, imported-object, toolchain/configuration, and review-context
identities remain valid. Check changed modules and affected consumers; retain
required combined builds, independent applications, and fresh cache/integrity
guards. Within one invocation, hash each unique file once and compare its
digest with every expected binding. Reuse across invocations requires verified
identity evidence.

Generate current status and required reporting fields from authoritative
registries. Preserve historical checkpoints and distinguish source-node, root,
citation, and implementation counts. Report import-root coverage separately
from actual compilation. A held module needs an explicit ownership/status
entry; absence from production imports does not prove it is uncompiled.

Keep work in progress bounded by validated interfaces and review capacity.
Release dependent tasks only after their prerequisites are sealed, independently
audited, and available under the campaign's dependency policy, and their real
consumer checks pass. Parallelize independent ready obligations. Measure
repeated checks, environment failures, and review waiting time before adding
process machinery.

## Running proof rounds

These rules come from a campaign of over a thousand graph nodes, run by an
orchestrator agent with a sweep script (one scheduling pass per worker
event), a scheduler that counts rounds per node, and a stall planner. Adapt
the thresholds; keep the distinctions.

- **Elaborate the landed export against the planned target.** At every
  landing, elaborate the export's type against its Lean target (its row in the
  targets table, see [Lean targets](lean-targets.md)) in a
  clean worktree (`example : type_of% A = type_of% B := rfl`, reported as
  exact, definitionally equal or different). The checker must reproduce the
  owner file's context: its module header, `open … in` lines, scoped notation
  and `open Classical` where decidability is synthesized. Each missing piece
  produced false "differs" reports until the checker handled it.
- **Park a node whose only blocker is an unlanded prerequisite.** If the only
  MAJOR finding of a review is that a prerequisite the proof needs has not
  landed, a fix round cannot succeed and wastes a round. Hold the node in a
  hold list that every automatic path respects: frontier dispatch, fix rounds,
  continuations and the stall-planner queue. Release it when the prerequisite
  lands.
- **Diagnose `BLOCKED` on an undeclared dependency before replanning.** A
  prover often stops because the proof needs a result that is not among its
  declared inputs. First check whether a landed result already supplies it.
  If it does, add the graph edge from the node to that result, leave the
  target unchanged, and resume the prover with a route hint: the edge's
  commit, the export to use, and a landed proof that can serve as a template.
  Change the target or decompose only when no landed result suffices.
  Evidence: in one campaign, eleven `BLOCKED` handoffs were closed by adding
  edges to landed results; ten needed no statement change, and one also
  needed a dimension guard under a standing author ruling.
- **Bound a round's time.** Interrupt a worker that passes its time budget
  (about twice the nominal budget) with `SIGINT`, not `SIGKILL`, so that its
  session can be resumed. Resume it with a short wrap-up instruction: make the
  owned file compile, record the exact remaining goals as Lean statements in
  the handoff, and set its status to `PARTIAL`. After the third round that is
  still `PARTIAL`, send the node to a stall planner. If the scheduler counts
  rounds by their directories, archiving a bad round (wrong session, premature
  target, false target) also resets that count. Record the attempt count
  separately, or the node will run more rounds than intended.
- **Decompose, then assemble explicitly.** A stall planner first decides
  whether the target is true for the exact Lean objects (defaults and guards
  included), whether its consumers need less, whether a prerequisite is
  missing, and whether the planner and reviewer read the source differently.
  It then writes helper targets that make the parent a short assembly. When
  the helpers land, an assembly round composes them. A generic "compose the
  landed helpers" returned `DONE` on the first assembly round for about 62 of
  68 decomposed nodes; six came back `PARTIAL`. The two of those given an
  explicit composition chain in their second assembly round (the helper
  exports in order, one private lemma per step) closed on that round. Give
  such a chain whenever an assembly round fails.
- **Review planned targets for truth and consumer sufficiency.** Plan reviews
  repeatedly rejected helper targets by explicit counterexample, or because
  per-application existential witnesses could not serve every consumer.
  Require a counterexample attempt on every proposed row, and a check that each
  consumer row can apply it. After a fixed number of failed plan rounds, hand
  the failing rows to a stronger stall planner that lists the rows needing an
  orchestrator decision.
- **Dimension guards under a standing ruling.** When the source fixes
  `d ≥ 1` globally and the author has given an explicit standing ruling, the
  orchestrator may add `hd : 0 < d` or `hd : 1 ≤ d` right after `{d : ℕ}` to
  an unproved target that is blocked only on `d = 0`, using the spelling of
  the guarded dependency. Without such a ruling, ask. Record each use as an
  author ruling in the plan row, list it in the next report, and check that
  every consumer row can supply the guard: an approved export with `hd` and a
  consumer without it is a review failure. Never add a guard to a proved,
  landed or frozen statement outside the successor procedure. The Lean side
  of `d = 0` is in `lean-learnings` ("Dimension guards").
- **Serialize landings.** The sweep script queues every accepted result for
  one background landing worker, which runs the checks and lands one item at a
  time. It never lands inline. Mark each review queued once, record a failed
  landing with its log tail, and report it once.
