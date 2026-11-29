# Lean targets for graph nodes

A source dependency graph records what each node says in the source. A prover
needs more: the exact Lean statement it must prove, in the project's carriers,
usable by every consumer. When the graph's nodes carry only source statements,
write and review Lean targets for them before proving starts. A prover then
receives one node and its target, and the target is the contract.

## Order

1. Run the [reuse survey](../../lean-project-architecture/references/reuse-survey.md)
   and settle the author's import and route decisions. Imports can change
   carriers and the toolchain pin, and planners record porting sources.
2. Run the foundations task and land it.
3. Run the area planners, review their rows and land them.
4. Prove from the frontier.

## Where targets live

Keep one canonical targets table per area, for example
`plans/<Area>/TARGETS.tsv` with node ID, Lean target on one line, owner file,
main export, and notes. The task graph that schedules proving joins it to the
source graph by node ID. Anchor nodes need no row: their target is the frozen
declaration's type, proved through the registered provider export.

## 1. Foundations

One foundations task writes the shared definitions that several areas need,
on top of the frozen definitions, and a conventions file: carriers,
coercions, naming and import layers. It also lists the guards that targets
may carry, such as dimension guards, and the author ruling that permits each;
see "Dimension guards" in `lean-learnings` and "Dimension guards under a
standing ruling" in [proof iteration](proof-iteration.md). A target carries a guard only under
such a ruling. Foundations follow the frozen-definition rules: literal source
objects, real bodies, no placeholders. Review and land them before area
planners start, so planners never invent competing copies.

## 2. Area planners

Split the graph into areas and give each area one planner. A planner writes,
for every open node of its area:

- **One declaration header** stating exactly the node's source statement:
  the source premises and only those, the source quantifier order (constants
  quantified before the parameters they must not depend on), and the frozen
  and foundation objects rather than private copies. A target that takes part
  of its own conclusion or a proof step as a hypothesis is wrong.
- **Consumer fit.** Check each consumer of the node: binder order, carriers,
  generality, and one shared witness where several consumers need the same
  one.
- **Area-owned definitions** that only this area needs, as real definitions in
  the area's own files.

The planner elaborates every target as `theorem … := by sorry` in a scratch
file against the foundations and area definitions, then deletes the scratch
file. It writes the area's targets table and a short plan: the area's
structure, a table of shared definitions and their owners, and every node
whose source statement is ambiguous, too weak for its consumers or unprovable
as written. A planner never strengthens or weakens a node silently; it flags
it for the orchestrator.

Planners write only their area's plan directory, the area's definition files
and their work directory. They do not touch the graph, frozen files,
foundations or scripts, and they do not use git.

## 3. Review and land the targets

A plan reviewer, preferably from a different model family than the planner,
checks each row against the source node and its consumers, and the area
definitions against the source. Land the passing rows; rows that fail go back
to the planner in a fix round. Proposed helper nodes and edges land only
through the same review and update the graph by a recorded amendment. Cap the
planner's fix rounds and send a persistently failing area to a stall planner;
the stall-planner rules in
[proof iteration](proof-iteration.md#running-proof-rounds), including the
counterexample and consumer checks, apply to plans as well.

## 4. Targets during proving

Targets are reviewed contracts, not frozen anchors, so they need no author
approval. They still bind:

- a prover never edits its own target; a target that turns out wrong or
  unusable goes back to the planner and its reviewer;
- each landed export is elaborated against its target, as in "Elaborate the
  landed export against the planned target" in
  [proof iteration](proof-iteration.md#running-proof-rounds); a different
  result does not land;
- the frontier lists only nodes whose target has landed.
