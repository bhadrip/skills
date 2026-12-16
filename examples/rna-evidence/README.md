# RNA Evidence · a mouse liver study you can check

**What changed in mouse liver between 24 and 96 hours after partial liver removal?** In six public samples, several injury-associated transcripts fell sharply. Two genes linked to liver metabolism rose. The cell-cycle markers disagreed. That last result matters because a single marker would have suggested a simpler story than the data support.

[Download the nine-slide lab presentation](RNA-Evidence.pptx?raw=true) · [Download the study and complete offline report](liver-demo.zip?raw=true) · [Claude Desktop extension](rna-evidence.mcpb?raw=true) · [Claude Code and Codex skill](rna-evidence-skill.zip?raw=true)

## Try it in five minutes

**To read the evidence**, unzip [liver-demo.zip](liver-demo.zip?raw=true) and open `liver-demo/rna-runs/99474fddb6dd492a/report.html` in a browser. No account or installation is needed. Expand **F01** to see the six Lcn2 measurements. Keep the folder together so the report can link to the tables.

**To run it in Claude Desktop**, use a computer that allows custom extensions and has [uv](https://docs.astral.sh/uv/getting-started/installation/). This research prototype is unsigned. Review the [source](../../rna-evidence) and [download hashes](SHA256SUMS) before installation.

1. Unzip the public study into a writable folder. In Claude Desktop, open Settings → Desktop app → Extensions → Manage → Advanced settings → Install Extension. In older versions, start at Settings → Extensions. Select [rna-evidence.mcpb](rna-evidence.mcpb?raw=true). See [Anthropic's local extension instructions](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop).
2. Choose the **liver-demo** folder containing counts.csv, samples.csv and study.json. The first launch needs internet access for Python dependencies. Use the included `review_study` prompt if available, or paste the question below.
3. Check that Claude proposes **96 hours relative to 24 hours**, three reported replicates per group, unknown batch and an exploratory comparison. Approve that plan if it matches. Ask Claude to verify the new run. Open the returned relative report path under liver-demo.

> Inspect this public study and ask me about anything missing. Explain which samples you would compare and wait for approval. Then run the analysis, verify it and show me one strong finding, the counts behind it and one conclusion these data cannot support. You can look up the public gene names in primary papers. Keep measurements separate from interpretation.

**To use Claude Code or Codex**, unzip the [skill](rna-evidence-skill.zip?raw=true). Copy the complete rna-evidence folder into `~/.claude/skills/` for Claude Code or `~/.agents/skills/` for Codex. Start a fresh session, invoke `/rna-evidence` or `$rna-evidence` and give the absolute path to the extracted public study. The [skill guide](../../rna-evidence/SKILL.md) includes the exact command-line fallback. No assistant API key is needed for the local calculations.

## What went in

The public [GEO series GSE125007](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE125007) accompanies [Epigenetic Compensation Promotes Liver Regeneration](https://pubmed.ncbi.nlm.nih.gov/31231040/). This example asks a narrower time-point question within wild-type mice. It is an exploratory reanalysis of a published study.

| File | What it tells us |
| --- | --- |
| [counts.csv](input/counts.csv) | 19,966 genes across six whole-liver samples. The matrix is 776,669 bytes. |
| [samples.csv](input/samples.csv) | Each sample's time point and GEO accession. Three replicates per group. |
| [study.json](input/study.json) | The question, direction of comparison, assumptions and summary permissions. |
| [source.json](input/source.json) | Original count-table URL, SHA-256, six selected columns and 39 excluded columns. |

The matching public records are [24 h replicate 1](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3561054), [2](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3561055), [3](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3561056) and [96 h replicate 1](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3561082), [2](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3561083), [3](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3561084). We treat the reported replicates as independent for exploratory testing. We have no verified animal IDs, processing batches or pre-surgery group in this comparison.

![Assigned counts and detected genes for all six samples](results/quality.png)

Each sample had 14.4–18.9 million assigned counts. We retained all six. Of the 19,966 genes, 15,549 had at least ten counts in total. For 15,546 genes the model returned a valid test. The other three have no usable P value.

![Sample PCA showing separation by time point](results/pca.png)

The first principal component explains 76.9% of variance in the 500 most variable transformed genes. Sample 96hrsWT_3 stands apart on the second axis. Processing batch or tissue composition could contribute. The [sample table](results/samples.csv) contains the coordinates.

## What came out

**838 genes were higher and 926 were lower at 96 hours.** Each met both criteria, an adjusted P value below 0.05 and at least a twofold estimated difference. The second threshold is a separate filter on the estimated effect. [Summary](results/metrics.json) · [Findings with evidence references](results/findings.json)

![Expression versus estimated change, with teal for higher and rust for lower](results/comparison.png)

| Finding | Gene | Model log₂ change | What to investigate |
| --- | --- | ---: | --- |
| F01 | Lcn2 | −9.70 | [Acute mouse liver injury](https://pubmed.ncbi.nlm.nih.gov/23376114/) provides context for the early high expression. |
| F02 and F03 | Saa2 and Saa1 | −9.39 and −7.46 | A reduction in acute-phase RNA is plausible. [The Saa1 study](https://pubmed.ncbi.nlm.nih.gov/35247611/) examined a different liver disease model. |
| F04 | Thrsp | +6.46 | [Mouse hepatic lipogenesis research](https://pubmed.ncbi.nlm.nih.gov/23348573/) links Thrsp to lipid synthesis. |
| F09 | Gck | +3.16 | [Mouse glucose-sensing research](https://pubmed.ncbi.nlm.nih.gov/22772466/) motivates a question about glucose handling. |

All five differences kept their direction when each sample was omitted in turn, with the normalization held fixed. This check uses descriptive means. It does not refit the model. Those papers supply context from other experiments. These measurements cannot establish which cells changed, whether enzyme activity increased or whether the liver regained normal function.

![The first twelve passing genes ranked by adjusted P, with within-gene standardized expression](results/patterns.png)

**A result that argues for caution.** Mki67 rose (+1.32 log₂, adjusted P 0.026) while Mcm5 fell (−2.50, adjusted P 1.2 × 10⁻¹²). Pcna and Top2a missed the filters. Removing 96hrsWT_1 reversed the descriptive Top2a difference. The selected markers do not establish an increase in cell division. Look at F13–F16. These additional markers were selected for review after inspecting the study.

## Trace F01 to one row

Find `ENSMUSG00000026822` on line 5,060 of [the input matrix](input/counts.csv). The archived run contains the full tables named below.

| Time | Raw counts for replicates 1, 2 and 3 | Mean normalized count |
| --- | --- | ---: |
| 24 h | 54,119 · 48,326 · 63,373 | 49,574.17 |
| 96 h | 78 · 30 · 57 | 59.11 |

For the first sample, divide 54,119 by the size factor 1.1917959 in samples.csv to get 45,409.62 in normalized.csv. Follow the same gene ID into genes.csv for the fitted effect of −9.70 log₂ and leave_one_out.csv for the six omission checks. The adjusted P value underflowed numerically. The report displays it as below 10⁻³⁰⁰. An extremely small model P value cannot resolve an unknown batch effect.

## What we tested

The [replay record](replay.json) compares a direct worker run with a separate environment launched from the packaged extension by an MCP client on the same Apple Silicon Mac. **Seven analytical files matched byte for byte.** We also checked missing input, a stale approval, revoked summary access and a changed results file. The [verification record](results/verification.json) lists the arithmetic checks. [Software versions](results/environment.json) and the [method guide](../../rna-evidence/references/review.md) document the analysis.

A separate run from the extracted skill took 16.39 seconds elapsed and peaked at 333,430,784 bytes of resident memory on this Mac, measured with macOS `/usr/bin/time -l` after dependency setup. That is about 318 MiB for this six-sample matrix. No GPU was used. This measurement excludes the chat application and does not predict requirements for raw sequencing or large single-cell data.

The MCP session exercised all five tools and the study prompt. Installation inside Claude Desktop and live conversations with Claude Code remain untested. Single-cell support is experimental and tested on synthetic data only. The worker runs locally, with one analysis at a time per study folder. This pilot has no hosted service, cloud queue, multi-user permissions or independent biological validation.

## Before using a private dataset

Make a new, protected folder outside Git. **Do not reuse the public study's summary permission.** Use the [intake template](../../rna-evidence/references/intake.md) and set `model_access` to `local_only` before inspection unless the lab authorizes disclosure. The worker creates a full local input copy for each run. The assistant can see plan metadata and aggregate findings in summaries mode. The worker makes no language-model calls. Online literature review is a separate assistant action requiring approved search terms. No unpublished samples were used for this example.

[Developer setup, manual MCP configuration and replay commands](DEVELOPMENT.md)
