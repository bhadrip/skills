# What the scientist supplies

Start with a question that specifies the tissue and the two groups. For example, “Which genes differ in whole liver at 96 hours compared with 24 hours, and which differences depend on one sample?” Ask the following only when unresolved.

- Which organism and tissue? Which group is the reference? A positive effect means higher expression in the comparison.
- Is this bulk RNA or a reviewed cell population? Which file contains untransformed gene counts? Rounded normalized data can look like counts. Confirm how the matrix was made and keep the genome build and annotation release in the study notes.
- What is one independent biological unit? Which rows are technical repeats, paired, pooled or repeated from a subject? Which batches, sex, time or other factors could coincide with a group? Stop for paired designs, repeated units or additional covariates that must be modeled.
- What may the assistant see? Is web search allowed, and which concepts can it disclose? Consult the lab's data rules first.

## One folder per study

Use UTF-8 CSV with a header and one JSON object. Keep all sample labels de-identified and simple. Record only the two selected groups. Put selection reasons and a list of omitted samples in optional source.json. Retain the original matrix separately.

**study.json** (illustrative values)

```json
{
  "question": "Which liver transcripts differ between late and early samples?",
  "organism": "Mus musculus",
  "tissue": "whole liver",
  "assay": "bulk",
  "counts": "untransformed",
  "reference": "early",
  "comparison": "late",
  "independence": "unknown",
  "model_access": "local_only",
  "limitations": "Batch information pending."
}
```

Use `independent` only for confirmed distinct units, `reported_replicates` for a public study with reported replicates and an explicit assumption of independence, or `unknown` for descriptive output. Use `local_only` for a private local report. `summaries` permits the plan, question, labels, limitations and aggregate results in assistant context. Web disclosure is a separate decision. Keep personal identifiers and secrets out of all fields. The app and tools may log prompts and paths. Local files include a copy of all inputs in each run. Use encrypted storage with appropriate permissions.

**samples.csv** (format illustration)

```csv
sample,condition,unit,batch
A1,early,animal01,unknown
A2,early,animal02,unknown
B1,late,animal03,unknown
B2,late,animal04,unknown
```

Use literal `unknown` for missing unit or batch. Mixed missing and known batch labels require clarification. Identical units cannot be analyzed as independent. Optional `geo` accepts GSM accessions. Two per group yields descriptive results only.

**counts.csv** for bulk (format illustration)

```csv
gene,A1,A2,B1,B2
gene_1,20,42,80,91
gene_2,130,113,89,76
gene_3,23,28,62,34
```

Each row is a unique gene and each column after gene matches one sample. Use the full unfiltered matrix. No FASTQ, TPM, FPKM, logged values or preselected gene lists. Counts must be nonnegative integers. The worker caps counts.csv at 250 MB and the sample sheet at 250 samples.

**cells.h5ad** instead of counts.csv for the experimental single-cell path. Set `assay` to `single_cell` and add `population` with the exact reviewed cell type. Requires unique cell and gene IDs, obs.sample, obs.cell_type, and sparse integer layers["counts"] in CSR or CSC format. Provide at least 10 selected cells per sample. The worker sums selected cells within each sample. Review annotation quality, coverage, doublets and cell QC upstream. File limit 500 MB and 100 million stored entries. Size checks are guardrails, not a memory guarantee. Use only trusted files. This path has synthetic test coverage only.
