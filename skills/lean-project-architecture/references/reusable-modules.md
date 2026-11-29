# Organize proofs for reuse

Read this when choosing module boundaries, assigning shared helpers, or
refactoring completed proof code. Keep the decisions in the existing plan
and worker handoffs; a separate architecture registry is unnecessary.

## Choose mathematical boundaries before dispatch

Use the existing library layout where it fits. Separate general mathematical
infrastructure from its specialization to the paper and from the final proof
assembly. A module should have a mathematical purpose and a small, useful
public interface. A worker name, campaign round or graph-node identifier is
not a permanent module boundary.

The source proof graph and the Lean import graph have different jobs. Several
proof nodes can use one module; one difficult node can require several
modules. The one-declaration rule for frozen anchor files does not apply to
ordinary implementation files. Group related definitions and lemmas together.

For each shared part, identify its home, intended exports, allowed imports,
current consumers and file owner. A short table in the existing plan is enough.
Keep dependencies flowing from general results to specialized arguments.
A reusable analysis module must not import the paper's main theorem or a
large project umbrella merely to get a notation or helper. Import the focused
module that actually provides the input. Introduce another layer only when
there is a real dependency or consumer to separate.

For example, a project using bounded scalar truncations might separate:

| Module | Contents | Consumers |
| --- | --- | --- |
| `Project/Analysis/Truncation.lean` | Scalar truncation, bounds and calculus | Integral lemmas and the PDE argument |
| `Project/MeasureTheory/TruncationEnergy.lean` | Integrability and nonnegative energy limits | The local energy argument |
| `Project/PDE/LocalEnergy.lean` | Apply those results to the weak equation | The main theorem |

This is an illustrative layout, not a requirement to create all three files.
If a library already provides one layer, import it. Keep a small cohesive
argument together until its dependencies or consumers justify splitting it.

## Export a usable API

Search existing libraries and earlier project modules before adding another
version of a helper. Give a new shared lemma one canonical home and a name
based on its mathematics. Keep implementation details private when consumers
do not need them; publish genuine reusable facts rather than leaving them
inside a large local proof.

State a reusable helper using the carriers, hypotheses and parameters it
actually needs. Avoid inheriting an entire PDE configuration or a section's
unused variables into an elementary scalar lemma. Choose generality for the
current use and credible reuse, not the largest possible type hierarchy.
Do not invent abstractions, instances or alternate definitions just to make
a result look general. Follow the pinned toolchain's visibility rules and
the repository's conventions for module headers and exposed definitions.

Give new public definitions the operations their consumers need: evaluation
or characterization lemmas, bounds, and suitable rewriting lemmas. Add simp
or extensionality attributes only when their orientation and use are clear.
Prefer using this API to repeatedly unfolding the implementation throughout
later proofs.

Keep the exact source-facing declarations and their mathematical meaning
fixed. General internal helpers may support them, but may not replace them
with a weaker target, extra premises or different definitions. A move that
changes a frozen export, namespace, definition identity or manifest-bound
imports follows the existing successor and audit rules. Ordinary helper
organization does not require freezing every helper.

## Limit rebuilds while developing and refactoring

Check what changes the public module data before assuming every edit needs
all consumers rebuilt. In a project using Lean's module system, theorem
proofs are private data. A proof-only edit can leave the public `.olean`
unchanged, allowing Lake to reuse downstream builds. A private import can
also stop implementation changes at a stable public wrapper. This depends
on the pinned toolchain, import modes and actual artifact contents; identical
printed theorem types alone do not establish an unchanged public module.
See the [module-system guidance](module-system.md#rebuild-boundaries).

Keep general foundations stable during proof work. Add cohesive new lemmas
in a focused module importing their actual prerequisites, rather than
repeatedly appending public declarations to a widely imported base file.
Do not immediately re-export each new module from that base or a project
umbrella: doing so widens the change again and can create an import cycle.
If a common definition really must change, coordinate it as a shared change.

Before moving declarations, distinguish the cases:

- **Proof/internal refactor:** keep public types and required exposure fixed;
  use private helpers and proof-only imports where appropriate. Check whether
  the public output actually stayed stable. Avoid gratuitous public helpers,
  global instances or attributes that enlarge the interface.
- **Public extraction or API change:** identify direct and transitive consumers
  from the actual import graph. Batch related moves, import changes and caller
  repairs in one integration step. During iteration, build the new or changed
  modules and representative affected consumers, then run the required affected
  build and audits before landing. Avoid restarting the entire rebuild after
  each exploratory edit; never skip a required landing check.
- **New work:** use a small stable foundation and separate extension modules
  where dependencies justify them. Preserve canonical names and ownership;
  extra files without narrower dependencies do not solve the rebuild problem.

For a large extraction, use an isolated branch/worktree when the repository
supports it. Keep the accepted base stable while preparing the new modules;
perform the dependency switch and affected validation together. A temporary
old import path may re-export the new home to ease migration if acyclic and
allowed, but public re-exports do not themselves isolate downstream builds.
Remove compatibility scaffolding when its consumers have migrated.

Do not hide a meaning-carrying source or frozen definition for build speed,
weaken a declaration, import all private data, force cached artifacts to
appear current, or suppress required checks. Cached downstream elaboration
does not by itself renew an audit of the changed implementation. Follow the
campaign's input-binding and proof-validation rules even when Lake can reuse
a consumer. Structural refactoring is worth scheduling when its reuse or
maintenance benefit justifies the one-time migration and rebuild cost.

For a staged structural migration, use a
[refactoring graph with build checkpoints](refactoring-graph.md). Traverse
ready change nodes bottom-up, building each node and its prerequisites while
leaving consumers that are about to be edited for their own turn. Represent
deferred unchanged-consumer checks and final integration as graph nodes too.
A local build is provisional until those checks are complete.

## Assign and review the boundaries

Before dispatching dependent proofs, the orchestrator assigns one owner to a
shared module and settles its required interface. Have that prerequisite
proved, reviewed and available under the campaign's dependency policy before
releasing consumers. Other writers request missing exports through the owner
instead of duplicating lemmas or editing the same shared file concurrently.
An implementation worker may keep small proof-local facts local; extracting
every have-step would obscure the argument.

The worker's handoff identifies new public exports, their home, import changes
and actual consumers. If the assigned interface cannot support the proof,
report the exact missing result rather than widening the source theorem's
hypotheses or importing the final theorem from below it.

A reviewer checks:

- Does the shared result belong in this module, and does an equivalent already exist?
- Can a consumer use its public API by importing the focused module, without copying local machinery or importing the full paper?
- Do the statement, definitions and constant dependencies retain their intended meaning?
- At the recorded review/integration checkpoint, do the changed module and affected real consumers build under the existing validation policy? During a staged migration, which consumer checks are still explicitly pending?

Use real consumers as evidence of reuse. When broader reuse is claimed but
not exercised by them, check a small independent application using only the
public interface and its stated hypotheses. Do not create artificial clients
or new testing machinery for every local helper. A one-line wrapper that
only reproduces the implementation theorem's exact application does not
establish a broader API claim.

## Refactor after proof development

Revisit boundaries during cleanup, using the rebuild-aware choices above.
Batch public moves and caller migrations rather than triggering a shared
rebuild for each small edit. Merge duplicate helpers into their canonical
homes and extract genuinely reusable facts from monolithic proofs;
keep final assembly short, and remove imports made unnecessary by the moves.
Keep frozen statements and definition semantics fixed; refresh affected
build and audit evidence under the campaign rules before retaining proof
status. Prefer a focused extraction to redesigning a working library around
hypothetical future projects.

Build the changed modules and their affected consumers, following the
repository's guards and audit requirements. Recheck names, visibility and
axioms where required. If claiming an elaboration improvement, profile and
measure it using the elaboration skills; a shorter file alone is not evidence
of a faster build.
