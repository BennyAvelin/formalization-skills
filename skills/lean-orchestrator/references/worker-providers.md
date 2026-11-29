# Worker providers: tools, usage balance and reserve

A campaign can run workers from several model providers, for example Codex
models and Claude models through their command-line clients. Rate-limit
windows then become a campaign resource, like CPU and memory. These rules come
from a campaign that balanced provers and reviewers across two providers while
the orchestrator itself ran on one of them.

## Give every worker the same tools

Workers from different providers must see the same environment, or their
results are not comparable and a review by one provider can depend on tools
the other lacked.

- Restrict a Claude worker to the tools a Codex worker has: shell, file read,
  edit and write, search, and a task list. Pass an explicit tool list
  (`--tools …`), `--strict-mcp-config` with an `--mcp-config` naming only the
  Lean language-server MCP, and `--disable-slash-commands`. Without
  `--strict-mcp-config`, account-level connector servers load as well.
- Disable the client's automatic memory for workers
  (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`), so that one worker's notes do not
  leak into another's context.
- Keep the same flags in every entry point: first dispatch, continuation
  rounds and fix rounds.

## Choose the provider by measured usage

- Pick a reviewer, and a prover for a new node, by the providers' current
  rate-limit utilisation: choose the provider whose most constraining window
  is lower, and never one at 90% or more when the other is below. When either
  snapshot is older than about an hour, fall back to wall-clock work of that
  kind in the last 24 hours, then to an alternation counter. Record the choice
  and its reason in the task directory.
- **Keep the prover sticky per node.** Continuations and fix rounds resume the
  worker's own session, and one provider cannot resume the other's. Store the
  provider in the node's directory and reuse it. A round that must change
  provider, such as a stall planner on a different model, starts a fresh
  session from the handoff.
- Account for tokens per provider format. A Codex thread reports cumulative
  usage, and a resumed round reports the thread total so far. Charge each run
  only the increase over the previous run of the same thread. A Claude
  invocation reports its own usage in its final result line.

## Reserve headroom for the orchestrator

When the orchestrator shares an account with some workers, those workers can
exhaust the window the orchestrator needs to keep monitoring.

- Stop picking the shared provider before its window fills: for example at 70%
  of the 5-hour window or 85% of the 7-day window. Count each running worker
  on that provider at an estimated few percent each, **including workers
  dispatched moments ago** that have not yet reported any usage. Without that,
  one sweep can dispatch several workers on one stale reading.
- Usage snapshots taken from finished workers' logs go stale while no worker
  of that provider finishes. When the newest snapshot is older than a few
  minutes, refresh it with a cheap local probe of the account's live windows
  (for the Claude client, `claude -p /usage`, which makes no model call). Rate
  limit the probe, run it under a non-blocking lock with a timeout, and keep
  the old snapshot if it fails. The live probe also includes the
  orchestrator's own usage, which worker logs never show.
- Skip the reserve only while the other provider is itself at its limit, and
  report that state.
