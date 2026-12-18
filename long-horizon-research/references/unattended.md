# Unattended runs

For a single working session, keep just enough written state to make each result and next move discoverable. For overnight or multi-day work, use a durable campaign location and an executor that can start another coordinator session. Choose a location and host within the user's authorization. A closed chat, sleeping computer, or disconnected runner can interrupt local work. Verify the execution path on the intended host.

## Durable state

Reuse equivalent project files when they exist. A small campaign can keep the brief and queue in one Markdown file. Larger campaigns benefit from an append-only attempt ledger, per-worker artifacts, and a short state summary. The names below are examples.

| Record | Minimum useful contents |
| --- | --- |
| Brief and protocol | Question, deliverable, scope, incumbent, evidence bar, assumptions, resource ceilings, exploration cutoff, final deadline, verification access, and authorized output destination. Preserve dated changes and their reasons. |
| State and queue | Latest decision, next actions in order, remaining time and compute, active jobs, IDs and locations, last verified checkpoint, and exact resume commands. Include blocked lanes, viable alternatives, and time reserved to close. |
| Attempt ledger | Stable attempt ID, parent or retry ID, prospective hypothesis and falsifier, command or search, code and input version, worker, seed or sample where relevant, budget and measured cost, artifacts, observed result, and decision. Capture negative and failed attempts. |
| Evidence and handoff | Links from each material claim to its inputs and checks, strongest contrary findings, accessible artifacts with hashes where useful, and the first unresolved question for the next researcher. |

Only the coordinator edits shared state. Give workers distinct worktrees or output directories. Keep credentials and unneeded raw data out of shared state. Write scheduler-visible state by atomic replacement. Capture job identity and intended outputs before launch, then record the executor's job ID and status. On restart, reconcile that ID and inspect artifacts before relaunching. Recover a complete output even if the previous session missed its status update. Give genuine retries a new attempt ID and retain the prior record.

A coordinator session should read the brief and current state, reconcile work in flight, and complete at least one substantive action if something is runnable. Save the outcome and select the next runnable action before yielding. When all work is already running, report the next meaningful check. Continue other lanes when one fails. Give transient failures a retry limit or backoff. A repeated failure under the same conditions should trigger diagnosis, a different approach, or retirement.

## Choose an executor

- Use a supported persistent session for an active research block. For a multi-day campaign, use an existing task scheduler or job service and durable state. For work that must continue while your computer is off, use an authorized host that remains available. Use the project's existing runner if it already covers these needs. [OpenAI long-running work](https://learn.chatgpt.com/docs/long-running-work) · [Non-interactive Codex](https://learn.chatgpt.com/docs/non-interactive-mode)
- When the user requests unattended execution, set up and verify the authorized trigger as part of starting the campaign. Check that it points at the right host, working directory, and campaign state. Choose a next-run cadence aligned with job duration and plan for the trigger to expire or stop on closeout.
- Keep one coordinator per campaign and bound worker concurrency. Apply cost and job limits at the executor or provider when supported. Reserve resources for work in flight before launching more. Use idempotent run IDs and a lease or equivalent guard where schedulers can overlap. Set a hard deadline and stop issuing new exploration before it so closeout can finish.
- Test one real restart from a new session with the old conversation unavailable. Confirm the next worker can find a checkpoint, reconstruct the pivotal evidence, avoid duplicate expensive work, and continue. For fragile jobs, confirm interruption and cancellation behavior with a cheap trial before launching them at scale.
- When no authorized unattended executor is available, perform as much of the campaign as possible and leave an exact resume point. Claim unattended operation only after verifying a working trigger and a successful resumed run.

## Optional local turn wrapper

[scripts/run_turn.py](../scripts/run_turn.py) wraps one coordinator command on a single macOS or Linux host using a lock on local storage. It starts only when `status` is `active` and the deadline is in the future, skips overlapping turns, and limits the command's running time. Use it from an already authorized scheduler. It does not schedule itself, allocate model spend, or control separately submitted cloud or batch jobs. Apply resource budgets and deadlines to those jobs through their executor.

Create a campaign directory with a `state.json` containing `status` and `deadline`. Use an ISO 8601 timestamp with an explicit time zone. Supported statuses are `active`, `paused`, `blocked`, and `completed`. Keep `active` while any authorized lane can make progress. Put other state in this file or link it from the campaign directory. For a configured Codex CLI, a scheduler entry can run the following with absolute paths and its normal permissions.

```sh
python3 /path/to/long-horizon-research/scripts/run_turn.py \
  --campaign /path/to/campaign --max-seconds 1800 -- \
  codex exec 'Use $long-horizon-research to resume the campaign at /path/to/campaign. Reconcile active work, advance a runnable line, and checkpoint the next decision.'
```

The wrapper runs the command in the caller's working directory. Configure the scheduler to start there. Its time limit applies to the invocation and its process group, with a short termination grace. Use a managed job executor for work that should survive coordinator sessions. On reaching the deadline, the wrapper skips further turns. Give closeout a scheduled opportunity before the deadline, including a contingency if the main search fails.
