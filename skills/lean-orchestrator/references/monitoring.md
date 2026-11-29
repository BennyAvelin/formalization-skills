# Monitoring running workers

A scheduling loop that dispatches a worker, waits for it to exit and acts on
its own status report sees nothing while the worker runs. It cannot catch a
worker that is stuck, far over budget or repeating itself, a worker editing
files it does not own or weakening its target, or a review that passes
something it should not. The orchestrator must watch the workers actively,
not only restart its loop.

## One dispatcher

Exactly one process acts on each worker exit: the orchestrator's own event
handling, or an unattended loop while the orchestrator is away, never both.
A serialized landing worker that only processes queued landings is not a
second dispatcher.

## Exits

On each exit, read the run's status file and final message (and the review,
for reviews), then take the standard next step from the scheduling rules in
[proof iteration](proof-iteration.md#running-proof-rounds): review, land, fix
round, continuation or stall planner. Diagnose a `BLOCKED` or crashed run by
hand before retrying it; a stale build artifact or a full disk is not a proof
failure.

## Check-ins

Every 20–30 minutes, and after an orchestrator restart, check:

1. **Running workers.** Time used against budget, time since last activity,
   and the same command repeated over and over. Handle overruns and repeated
   failures by the rules in "Bound a round's time" and "Decompose, then
   assemble explicitly" in [proof iteration](proof-iteration.md#running-proof-rounds).
2. **Write sets.** Changed files that no unlanded task owns, and edits to
   frozen files, foundations, shared definition files or scripts. Stop the
   worker responsible and revert only its stray edits.
3. **New landings.** Compare each landed declaration with its Lean target
   (see [Lean targets](lean-targets.md)), and read the headers of new files.
4. **Reviews.** Occasionally read a passed review against the proof itself.
   A reviewer that passes too easily is a campaign-wide risk.
5. **Machine.** Disk space, memory and the compile gate (see
   [machine resources](machine-resources.md)); stop dispatching below a
   free-space threshold.
6. **Usage.** Provider windows and the orchestrator's reserve (see
   [worker providers](worker-providers.md)).

Then refresh the campaign status page if one exists (`campaign-status-page`)
and list anything needing the owner as a question there.

## When the orchestrator is away

An unattended loop (wait for an exit, then take the standard step) is a
fallback for when the orchestrator cannot run check-ins. Stop it when the
orchestrator returns, then run a full check-in.
