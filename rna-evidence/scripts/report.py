"""Offline HTML report. Figures are generated from the same tables as the findings."""

import base64
import html

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from intake import write


def e(x):
    return html.escape(str(x))


def fmt(x):
    return f"{x:,.2f}"


def qfmt(x):
    return (
        "unavailable"
        if not np.isfinite(x)
        else ("<1e-300" if x < 1e-300 else f"{x:.2g}")
    )


BLUE = "#2260a2"
TEAL = "#007d73"
INK = "#132d39"
RED = "#ab4527"


def plots(out, q, genes, n, met, ref, case, focus):
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.labelcolor": INK,
            "text.color": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "svg.hashsalt": "RNA-evidence",
        }
    )

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(
            out / (name + ".png"), dpi=160, bbox_inches="tight", facecolor="white"
        )
        plt.close(fig)

    colors = [BLUE if g == ref else TEAL for g in q.condition]
    h = min(14, max(2.4, len(q) * 0.32 + 0.8))
    fig, axes = plt.subplots(1, 2, figsize=(10, h))
    for ax, col, title in zip(
        axes, ["total", "detected"], ["Assigned counts (millions)", "Genes detected"]
    ):
        ax.barh(
            range(len(q)),
            q[col] / (1e6 if col == "total" else 1),
            color=colors,
            height=0.68,
        )
        ax.set_yticks(range(len(q)), q.index if len(q) <= 32 else [""] * len(q))
        ax.set_title(title, loc="left")
        ax.invert_yaxis()
    save(fig, "quality")
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for group, color, marker in [(ref, BLUE, "o"), (case, TEAL, "^")]:
        z = q[q.condition == group]
        ax.scatter(z.PC1, z.PC2, s=66, color=color, marker=marker, label=group)
        if len(q) <= 14:
            for j, (k, row) in enumerate(z.iterrows()):
                ax.annotate(
                    k,
                    (row.PC1, row.PC2),
                    xytext=(5, 6 if j % 2 == 0 else -14),
                    textcoords="offset points",
                    fontsize=8,
                )
    for axis, pct, key in zip(
        [ax.set_xlabel, ax.set_ylabel], met["pca_percent"], ["PC1", "PC2"]
    ):
        axis(f"{key} · {pct:.1f}%")
    ax.margins(x=0.23, y=0.22)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.14), ncol=2, frameon=False)
    ax.grid(alpha=0.14)
    save(fig, "pca")
    fig, ax = plt.subplots(figsize=(9, 3.7))
    delta = genes.log2FoldChange if met["model"] else genes.display_delta
    magnitude = np.log10((genes.reference_mean + genes.comparison_mean) / 2 + 1)
    col = (
        np.where(genes.passes, np.where(delta > 0, TEAL, RED), "#bfcad0")
        if met["model"]
        else "#7193aa"
    )
    ax.scatter(magnitude, delta, c=col, s=5, alpha=0.68, linewidths=0)
    ax.axhline(0, color=INK, lw=0.65)
    ax.set_xlabel("Mean normalized expression · log10(1 + mean)")
    ax.set_ylabel(
        "Model log2 fold change" if met["model"] else "Descriptive log2 difference"
    )
    save(fig, "comparison")
    ids = focus[:12]
    if ids:
        z = np.log2(n[ids].T + 1)
        scaled = z.sub(z.mean(axis=1), axis=0).div(z.std(axis=1).replace(0, 1), axis=0)
        fig, ax = plt.subplots(figsize=(9, max(2, len(ids) * 0.32 + 1)))
        a = ax.imshow(scaled, aspect="auto", cmap="RdBu_r", vmin=-2, vmax=2)
        ax.set_yticks(range(len(ids)), genes.loc[ids, "label"])
        ax.set_xticks(range(len(q)), q.index, rotation=24, ha="right") if len(
            q
        ) <= 20 else ax.set_xticks([])
        fig.colorbar(a, ax=ax, label="Within-gene z score")
        save(fig, "patterns")


def render(out, d, m, x, plan, q, r, n, met):
    ref, case = d["reference"], d["comparison"]
    model = met["model"]
    a = m.condition == case
    focus = list(r[r.passes].head(12).index if model else r.head(12).index)
    if model:
        for symbol in ["Gck", "Mki67", "Pcna", "Mcm5", "Top2a"]:
            if d.get("source") == "GSE125007":
                for g in r.index[r.label == symbol]:
                    if g not in focus:
                        focus.append(g)
    plots(out, q, r, n, met, ref, case, focus)

    def image(name, alt):
        data = base64.b64encode((out / (name + ".png")).read_bytes()).decode()
        return '<img alt="' + alt + '" src="data:image/png;base64,' + data + '">'

    by = case + " vs " + ref
    summary = (
        f"{met['higher']:,} higher and {met['lower']:,} lower"
        if model
        else "Descriptive comparison"
    )
    caveat = (
        "Estimates assume independent samples and an adequate design. Adjusted p-values apply to a test against zero. The twofold cutoff is an extra effect-size filter."
        if model
        else "No significance testing. Unknown independence or limited replication prevents inference. Group differences are descriptive."
    )
    if plan["batch_adjusted"]:
        caveat += " The model includes batch. Sample means and leave-one-out displays are unadjusted."
    elif not plan["batch_known"]:
        caveat += " Batch is unknown and could explain differences."
    if d["assay"] == "bulk":
        caveat += (
            " Whole-sample RNA cannot separate cell mixture from within-cell changes."
        )
    else:
        caveat += " Pseudobulk results depend on the supplied population labels."
    claims = [
        dict(
            id="F00",
            kind="observed",
            statement=summary + " · " + by,
            evidence=["metrics.json", "genes.csv", "samples.csv", "filter.csv"],
            limits=caveat,
        )
    ]
    cards = []
    for i, g in enumerate(focus, 1):
        row = r.loc[g]
        label = row.label
        change = float(row.log2FoldChange if model else row.display_delta)
        if not np.isfinite(change):
            continue
        title = f"{label} · {change:+.2f} " + (
            "log2 fold change" if model else "log2 difference"
        )
        support = (
            ("Passes both filters" if row.passes else "Does not pass both filters")
            if model
            else "Descriptive only"
        )
        if model:
            support += " · adjusted P " + qfmt(row.padj)
        tag = f"F{i:02d}"
        loo = (out / "leave_one_out.csv").exists()
        check = (
            (
                "Same direction after every omission"
                if row.stable_sign
                else "Direction depends on the sample set"
            )
            if loo
            else "Too few samples to check omissions"
        )
        evidence = [
            "genes.csv",
            "normalized.csv",
            "samples.csv",
            "input/counts.csv" if d["assay"] == "bulk" else "pseudobulk.csv",
        ]
        if loo:
            evidence.append("leave_one_out.csv")
        if d["assay"] == "single_cell":
            evidence += ["input/cells.h5ad", "input/study.json"]
        claims.append(
            dict(
                id=tag,
                kind="observed",
                statement=title + " · " + by,
                gene=g,
                estimate=change,
                metric="log2FoldChange" if model else "display_delta",
                support=support,
                sensitivity=check,
                evidence=evidence,
                limits=caveat,
            )
        )
        lines = []
        for s in q.index:
            width = 100 * n.loc[s, g] / max(n[g].max(), 1)
            lines.append(
                f'<tr><td>{e(s)}</td><td>{e(q.loc[s, "condition"])}</td><td>{x.loc[s, g]:,}</td><td>{q.loc[s, "divisor"]:.5g}</td><td>{fmt(n.loc[s, g])}</td><td><div class="bar" style="background:{TEAL if a[s] else BLUE};width:{width:.3f}%"></div></td></tr>'
            )
        cards.append(
            f'<details id="{tag}"><summary>{tag} &nbsp; {e(title)}</summary><p>{e(support)} · {e(check)}</p><div class="scroll"><table><tr><th>Sample</th><th>Group</th><th>Count</th><th>Divisor</th><th>Normalized</th><th>Relative</th></tr>{"".join(lines)}</table></div><p>Source row <code>{e(g)}</code> · {" · ".join(evidence)}</p></details>'
        )
    write(out / "findings.json", claims)
    chips = "".join(
        f"<span>{e(k)} · {v} samples</span>" for k, v in plan["groups"].items()
    )
    paths = [
        "plan.json",
        "input/study.json",
        "input/samples.csv",
        "samples.csv",
        "filter.csv",
        "normalized.csv",
        "genes.csv",
        "findings.json",
        "metrics.json",
        "manifest.json",
        "verification.json",
        "environment.json",
    ]
    for f in (
        "leave_one_out.csv",
        "input/source.json",
        "input/counts.csv",
        "pseudobulk.csv",
        "input/cells.h5ad",
    ):
        if (out / f).exists():
            paths.append(f)
    links = " ".join(f'<a href="{f}">{f}</a>' for f in paths)
    literature = ""
    if d.get("source") == "GSE125007" and d["organism"] == "Mus musculus":
        literature = """<h2>Biological context for the public example</h2>
        <p>Follow Lcn2 and Saa1 to the injury and acute-phase literature, and Thrsp and Gck to liver metabolism. These links supply context from other studies. Test which explanation fits the measurements and look for contradictory evidence. No protein activity or metabolic flux was measured here.</p>
        <a href="https://pubmed.ncbi.nlm.nih.gov/23376114/">Lcn2 · liver injury</a> <a href="https://pubmed.ncbi.nlm.nih.gov/35247611/">Saa1 · acute phase</a> <a href="https://pubmed.ncbi.nlm.nih.gov/23348573/">Thrsp · lipogenesis</a> <a href="https://pubmed.ncbi.nlm.nih.gov/22772466/">Gck · glucose metabolism</a>"""
    effect_key = (
        f"{met['tested']:,} genes tested. Teal indicates higher and rust lower at BH-adjusted P below 0.05 and absolute log2 fold change at least 1."
        if model
        else "Values show the difference in log2 of group mean plus one."
    )
    text = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>RNA evidence · {e(by)}</title><style>
    *{{box-sizing:border-box}}body{{margin:0 auto;padding:32px 5vw 70px;max-width:1080px;font:17px/1.55 system-ui;color:#142f3c;overflow-wrap:anywhere}}h1{{font:600 clamp(28px,4vw,46px)/1.15 Georgia;margin:14px 0}}h2{{font-size:24px;margin:38px 0 8px}}small,b,a{{color:#00665d}}span,a{{display:inline-block;margin:3px 6px 3px 0;background:#e6f4f0;padding:5px 9px;border-radius:5px;font-size:14px}}.note{{padding:16px;border-left:4px solid #bd622f;background:#fff4e9}}img{{width:100%;height:auto}}details{{border-top:1px solid #cdd9de;padding:13px 0;break-inside:avoid}}summary{{cursor:pointer;font-weight:600}}table{{width:100%;font-size:14px;text-align:right;white-space:nowrap}}th,td{{padding:5px}}.scroll{{overflow:auto}}.bar{{height:9px}}th:first-child,td:first-child{{text-align:left}}p{{max-width:80ch}}code{{font-size:14px}}@media print{{body{{font-size:11pt}}img{{max-height:280px;object-fit:contain}}}}
    </style><main><small>RNA EVIDENCE &nbsp; / &nbsp; RESEARCH DRAFT &nbsp; / &nbsp; {e(d["assay"])}</small><h1>{e(d["question"])}</h1>
    <p>{e(d["organism"])} · {e(d["tissue"])} · {e(by)} {e(d.get("population", ""))}</p>{chips}
    <p class="note">{e(caveat)} {e(d.get("limitations", ""))}</p>
    <h2>01 &nbsp; Data quality</h2><p>{len(q)} samples · {x.shape[1]:,} input genes · {met["features_retained"]:,} retained with at least 10 total counts. No automatic sample exclusions.</p>{image("quality", "Sample totals and gene detection")}
    <h2>02 &nbsp; How samples relate</h2><p>Principal components of log2(normalized counts + 1), using up to 500 most variable genes. Separation can reflect batch or composition.</p>{image("pca", "Sample-level principal components")}
    <h2>03 &nbsp; {e(summary)}</h2><p>{e(by)} · {e(met["normalization"])}. {effect_key}</p>
    {image("comparison", "Effect versus mean expression")}
    <h2>04 &nbsp; Evidence for individual findings</h2><p>Open a gene to see every input count and normalization divisor. {("Top passing genes by adjusted P." if model else "Largest absolute descriptive differences.")} The heatmap is standardized within each gene.</p>
    {image("patterns", "Normalized measurements by gene and sample") if focus else "No passing genes."}
    <p>Omission checks recalculate the descriptive difference after dropping one sample at a time with fixed normalization. They do not refit the model. {"The public mouse example includes additional cell-cycle and metabolic markers for context." if d.get("source") == "GSE125007" else ""}</p>
    {"".join(cards)}{literature}
    <h2>05 &nbsp; Review and reproduce</h2><p>Computational observations awaiting scientific review. Verify the manifest before reuse. The local bundle contains the following files.</p>{links}
    <p>Plan <code>{plan["approval"]}</code></p></main></html>"""
    (out / "report.html").write_text(text, encoding="utf-8")
