---
name: long-horizon-research
description: Run or resume bounded research campaigns where new evidence determines the next round. Use for autonomous or multi-agent hypothesis testing, experimentation, proofs, technical investigations, or evidence-led decisions that need multiple cycles, independent verification, and continuity across sessions. Use the direct workflow for one-off lookups, routine coding, and ordinary status monitoring.
---

# Long-Horizon Research

Own the decision or research question through evidence and closeout. Take responsibility for proposing the next hypothesis, running its cheapest meaningful test, and acting on the outcome. A requested execution campaign starts with real work. A planning request stops at the requested plan.

## Establish the campaign

- Read the project's instructions, artifacts, prior results, and active work first. State the decision or question, strongest incumbent or rival, minimum evidence that could change the answer, and what counts as a supported negative or inconclusive outcome.
- Record the authorized resources, deadline, and closing window. Protect time and resources for confirmation and reporting before spending the exploration budget. With no explicit budget, use existing authorized resources for a bounded first pass. Set a disclosed stopping point and begin. Ask only about a material choice or permission that actually blocks progress. Keep independent work moving.
- Decide which evidence the agent can directly verify. Run a small baseline or a known-case check, including a failure the checker should catch. For a multi-session run, rehearse a handoff or restart early. Read [Evidence by research type](references/evidence.md) to adapt the comparison and confirmation design. Read [Unattended runs](references/unattended.md) for durable state and scheduled execution.

## Run a portfolio of hypotheses

- When subagents are available and independent work would improve coverage or verification, explicitly delegate. Give one worker prior art and alternative framings. Give experiment workers different mechanisms or failure modes. Use an independent reviewer for decision-changing results. Have workers form initial hypotheses or judgments before sharing conclusions. Then combine the useful observations and assign the next wave. Use the available concurrency and resource budget.
- Give each assignment a question, rival explanation, falsifying observation, budget, evidence contract, and isolated write location. The coordinator owns promotion, the authoritative ledger, and shared writes. Collect raw evidence with provenance. When delegation is unavailable, work through independent lines in successive passes and describe the review that was actually possible.
- In the first round, cover genuinely distinct mechanisms. Include the strongest simple explanation and a plausible approach from a neighboring field. Try broad, inexpensive pilots before expensive combinations. Use simpler baselines and component tests to tell whether a gain comes from the idea, extra resources, or measurement bias. Cross promising components when their interaction would change the decision. Log failed and null runs so later workers can avoid duplicates.

## Turn results into the next decision

After each batch, record what changed, which explanation survived, what is uncertain, and the next action. Allocate effort by how much the result could change the decision, evidence quality, and cost. Promote promising branches to stronger checks. Stop branches whose mechanism or resource case fails. When successive batches vary the same idea without changing the decision, audit the evaluator and diagnose the limiting factor, then test a different mechanism. Refresh the frontier without waiting for the user to supply an idea.

Keep a durable ledger with planned and actual conditions, including search effort, failures, assumptions, provenance, and artifacts. Assign stable IDs to prevent duplicate work. Resume from observed state and reconcile active jobs before retrying. Keep large artifacts and scratch work in designated locations. Preserve existing edits, keep workers isolated, and integrate only reusable code and decision evidence into shared files.

## Confirm and close

Freeze the candidate, strongest controls, claim, and confirmation procedure before evaluating fresh evidence when the task permits. Test the exact claim with a deterministic check, clean replay, independent source, fresh sample, or adversarial case appropriate to the domain. A reviewer should see the task, criteria, and raw artifacts and reach their own verdict before seeing the author's conclusion where practical. If verification is unavailable, state what evidence was actually obtained and calibrate the claim to it.

Finish when the decision meets its evidence bar, credible paths are ruled out, or the authorized envelope ends. Deliver the decision, strongest supporting and contrary evidence, uncertainties, and exact replay or verification steps. A bounded run can close as inconclusive. State whether a later run would need a new source, method, or authorization. At progress checks, report discoveries, abandoned branches, and the next decision. Use the requested cadence for long runs and treat routine updates as informational.
