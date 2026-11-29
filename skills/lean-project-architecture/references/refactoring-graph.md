# Refactor along a checked build frontier

Use this for a structural refactor whose intermediate edits would otherwise
rebuild many consumers that are about to be edited too. Plan the migration
first, then compile only the current targets and their prerequisites during
iteration. Keep postponed checks explicit and complete them before integration.

This is a module-and-task graph derived from the old and intended Lean import
graphs. It accompanies the mathematical source proof graph; it neither replaces
that graph nor uses source-extraction tooling to infer implementation status.
Keep frozen statements, definitions, visibility and quarantine rules intact.

## Plan changes and validation together

Use the existing project plan and task records; no new graph format or runner
is required. Record a known-good baseline or reuse current valid build evidence.
Identify the changed module homes, exports and imports, and all affected
consumers from the actual import graph. Include dependencies through instances,
notations and metaprogramming rather than relying only on textual name use.

Make each node a coherent change or a validation checkpoint. Record:

- Owned files, intended public exports and the change being made.
- Predecessors whose current outputs this node needs.
- Explicit project-approved build targets and required local checks.
- Consumers scheduled for later changes, plus unchanged affected consumers
  whose checks are deferred and the checkpoint that will check them.
- Which evidence is current, which is invalidated, and what remains pending.

An edge A → B means B needs the completed current output of A. Group tightly
coupled moves if they cannot form a valid intermediate dependency boundary.
Do not use placeholders or stale artifacts to break an import cycle. A newly
discovered dependency must be added to the plan before its result is consumed.

## Build through the current node

For a chain where B imports A and C imports B:

| Step | Edit/check | Build target | Still pending |
| --- | --- | --- | --- |
| R1 | Refactor A | A and its actual prerequisites | Migration of B and C; affected unchanged consumers |
| R2, after R1 | Update B | B, reusing current A where valid | Migration of C |
| U, after its changed prerequisites stabilize | Check unchanged affected consumer U | U and its prerequisites | Any other recorded consumer checks |
| R3, after R2 | Update C | C and its prerequisites | Integration checks |
| Final | Complete the migration | Required roots/module coverage, guards and audits | None before landing |

In an ordinary Lake project, an explicit target such as
`lake build Project.B` builds B and the dependencies it needs, not every
module importing B. Use the repository's approved wrapper when required.
Do not invoke an umbrella/default target after every exploratory edit if
it includes consumers deliberately scheduled for later migration.

At R1, leave B and C unbuilt while their migration is pending. At R2, build B
after editing it, leaving C for R3. In a branching graph, this is a frontier
of ready nodes rather than one linear sequence. An unchanged consumer waits
until all of its changed prerequisites are ready, then gets an explicit check.
If that check reveals a necessary edit, add the repair task and its checks
instead of omitting the consumer.

This only works when the build target's own dependency closure is ready.
If A still imports a module scheduled later, bring that prerequisite forward
or regroup the tasks. There is no permission to tell Lake to ignore a required
dependency. Logs and source/artifact identities must describe what was built.

## Keep local progress separate from acceptance

A node-local build makes the node locally checked. It does not certify its
pending downstream consumers, a complete refactor or a source theorem.
Keep those statuses distinct in the existing task records.

Follow the campaign's prerequisite-admission and review rules before releasing
a dependent worker. If review of a node requires a real consumer that is about
to be migrated, stage them together and review the completed packet when that
consumer is ready; do not call the earlier local build a passed consumer check.
Public API moves and edits to frozen identities still follow their existing
approval and audit rules.

Work with deferred consumers in an isolated workspace when they may be broken
between steps. Leave the accepted production snapshot available to other
campaign work. Assign shared files one owner; independently ready nodes can
run in parallel only with disjoint ownership and current prerequisites.

Once a predecessor is settled, avoid reopening it while its consumers migrate.
If its bound inputs or public output change again, invalidate affected checks,
update the graph and revisit the necessary descendants. Private implementation
changes may let Lake replay consumers, but their input-bound audits can still
need renewal. Never alter cache traces, reuse incompatible artifacts or turn
an old successful consumer build into evidence for the new inputs.

## Close the graph before landing

At the integration checkpoint:

1. Complete every edit node and every deferred unchanged-consumer check.
2. Remove temporary migration scaffolding when no longer needed, checking
   that it did not introduce cycles or change approved public semantics.
3. Build the required roots and affected module coverage. A default target
   that omits owned modules is not a complete check of the refactor.
4. Run the required statement/definition, axiom, kernel and audit checks for
   the changed evidence, then land under the repository's normal policy.

If policy requires a full build at each landing, keep the migration as one
batch and land only when it is complete. Local target builds during that batch
remain development evidence, not exceptions to the landing requirements.
Lake can reuse valid earlier outputs at the final checkpoint; a public change
can still require rebuilding its real dependents. The graph avoids checking
the same soon-to-be-edited consumers repeatedly, not all rebuild work.

See the [Lean 4.33.1 migration experiment](../../../docs/REFACTOR_FRONTIER_EXPERIMENT.md)
for a small checked example, and [Lake's build documentation](https://lean-lang.org/doc/reference/latest/Build-Tools-and-Distribution/Lake/)
for target selection. Use [module rebuild boundaries](module-system.md#rebuild-boundaries)
where public/private separation can additionally stop propagation.
