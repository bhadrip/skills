# Evidence by research type

Use the mode that matches the uncertainty. A campaign may use several modes. Write the proposed finding and what would falsify it before seeing the confirmation result.

| Research type | Search and compare | Confirm |
| --- | --- | --- |
| Empirical, ML, or optimization | Reproduce a strong incumbent. Use development data for rapid screens. Match data, tuning opportunities, resources, hardware, and output contracts. Compare an ablation, a simple rival, and equal-budget random search when claiming a search method helps. If optimizing a proxy, directly measure the actual outcome before promotion. | Freeze candidates and analysis, then evaluate new or sequestered data. Report independent seeds or replicates where variance matters, paired comparisons where appropriate, uncertainty, and relevant operating costs. Account for many tried candidates and name the actual scope of the inference. |
| Theory or mathematics | Record the exact statement, quantifiers, and assumptions. Explore examples, counterexamples, restricted cases, known results, and independent proof strategies. Use computation to find witnesses or check local claims. | Check the final artifact against the original statement. Inspect assumptions and proof dependencies. Use a checker where practical. Expert or independent review should focus on gaps and interpretation. Record whether the result is a verified proof, candidate proof, partial result, or counterexample. |
| Engineering or systems | Capture the actual failure or the incumbent's measured behavior. Explore distinct causes or designs. Version the output and evidence contract. Compare changes on a shared fixture and include a representative workload that could reverse the decision. Check whether a nominal improvement survives realistic workloads, resource limits, and end-to-end measurement. | Reproduce from a clean environment with raw telemetry and representative workloads. Include edge cases and failures, and use an independent check for the measured outcome when feasible. |
| Literature synthesis or strategic diligence | Search primary sources and opposing explanations in parallel. Track queries, search boundaries, source dates, and negative searches. Treat repeated claims resting on one original source as a single line of evidence. | Verify decisive quotations, numbers, and provenance directly. Compare independent evidence and material counterexamples. Distinguish reported fact, inference, and unknown. Record what evidence would change the decision. |

## Adapt the search before spending more

- If the effect disappears against a matched rival, isolate the component or change branches.
- If the oracle or best-case opportunity is small, try finding better evidence before refining selection.
- If a model performs well on examples it rarely reaches, compare eligibility, selection, and final decision as separate steps. Measure helpful and harmful changes.
- If the benchmark rewards shortcuts, hold the evaluator fixed, add tests where the shortcut fails, or compare with an independent outcome measure. Keep any amended check and reason in the record. Prior exposure can turn a benchmark into development evidence for later rounds.
- If every worker starts from the same assumption, assign an independent challenger to test that assumption. Share validated building blocks afterward so subsequent trials can combine them.
- If tools or infrastructure are consuming the budget, measure the bottleneck and fix it when that unlocks more decision-changing experiments. Keep moving on unaffected branches.

## Published examples

These examples motivate parts of the workflow. Use the project's evidence and resource envelope to choose which patterns apply.

- Anthropic's research system uses a lead and specialized parallel search agents. Its long-running coding harness uses explicit handoffs and a distinct evaluator. [Multi-agent research](https://www.anthropic.com/research/multi-agent-research-system) · [Long-running harness design](https://www.anthropic.com/research/harness-design-long-running-apps)
- OpenAI's Navier–Stokes report describes varied starting formulations, reallocating resources after a neighboring result, sharing useful findings between groups, and a separate Lean verification pass. The reported effort used an internal model and frontier-scale compute. [Research report](https://openai.com/index/navier-stokes-solution/)
- DeepMind's AlphaEvolve uses automated evaluation to guide candidate generation and selection. Harmonic's Aristotle uses formal checks for completed proofs. [AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) · [Aristotle](https://www.harmonic.fun/news/imo-gold/)
- Sakana's Agentic Scientist gives parallel workers scripted evaluators and shared research memory. Its technical report distinguishes model-reviewed manuscript scores from independent scientific evidence. [The Agentic Scientist](https://pub.sakana.ai/agentic-scientist/)
