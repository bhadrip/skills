"""Fixed two-group analysis. Sample is the unit, including for annotated cell data."""

from pathlib import Path

import numpy as np
import pandas as pd
from intake import write
from scipy.stats import false_discovery_control
from sklearn.decomposition import PCA


def compute(out, d, m, x, plan):
    ref, case = d["reference"], d["comparison"]
    keep = x.sum(axis=0) >= 10
    z = x.loc[:, keep].copy()
    if z.shape[1] < 2 or (z.sum(axis=1) == 0).any():
        raise ValueError("Insufficient nonzero counts after filtering.")
    a = m.condition == case
    b = ~a
    infer = plan["mode"] == "exploratory_model"
    if infer:
        from pydeseq2.dds import DeseqDataSet
        from pydeseq2.ds import DeseqStats

        if z.shape[1] < 100:
            raise ValueError(
                "Too few retained features for the dispersion model. Review input."
            )
        model = DeseqDataSet(
            counts=z,
            metadata=m.copy(),
            design="~batch+condition" if plan["batch_adjusted"] else "~condition",
            n_cpus=1,
            quiet=True,
        )
        model.deseq2()
        stat = DeseqStats(
            model,
            contrast=["condition", case, ref],
            alpha=0.05,
            independent_filter=False,
            n_cpus=1,
            quiet=True,
        )
        stat.summary()
        f = pd.Series(model.obs["size_factors"], index=m.index)
        res = stat.results_df[["log2FoldChange", "lfcSE", "pvalue", "padj"]].copy()
        ok = res.pvalue.notna()
        if not ok.any():
            raise ValueError("No valid tests. Review the count model.")
        np.testing.assert_allclose(
            res.loc[ok, "padj"],
            false_discovery_control(res.loc[ok, "pvalue"].values),
            atol=1e-10,
        )
    else:
        f = z.sum(axis=1) / 1e6
        res = pd.DataFrame(index=z.columns)
    n = z.div(f, axis=0)
    if not np.isfinite(n.values).all():
        raise ValueError("Invalid normalization.")
    delta = lambda c, r: np.log2(n.loc[c].mean() + 1) - np.log2(n.loc[r].mean() + 1)
    res["display_delta"] = delta(a, b)
    res["reference_mean"] = n.loc[b].mean()
    res["comparison_mean"] = n.loc[a].mean()
    if min(a.sum(), b.sum()) >= 2:
        checks = pd.concat(
            [delta(a & (m.index != s), b & (m.index != s)) for s in m.index], axis=1
        )
        checks.columns = m.index
        checks.to_csv(out / "leave_one_out.csv", index_label="gene")
        res["stable_sign"] = (
            np.sign(checks).eq(np.sign(res.display_delta), axis=0)
        ).all(axis=1)
    else:
        res["stable_sign"] = False
    refmap = Path(__file__).parent.parent / "references" / "mouse.tsv"
    symbols = (
        dict(pd.read_csv(refmap, sep="\t", dtype=str).values)
        if d["organism"] == "Mus musculus" and refmap.exists()
        else {}
    )
    res["label"] = [symbols.get(i, i) for i in res.index]
    if infer:
        res["passes"] = (res.padj < 0.05) & (res.log2FoldChange.abs() >= 1)
        res = res.sort_values(
            ["passes", "padj"], ascending=[False, True], kind="stable"
        )
    else:
        res = res.sort_values("display_delta", key=abs, ascending=False, kind="stable")
    q = m[["condition", "unit", "batch"]].copy()
    if "cells" in m:
        q["cells"] = m.cells
    if "geo" in m and m.geo.str.fullmatch("GSM[0-9]+").all():
        q["geo"] = m.geo
    q["total"] = x.sum(axis=1)
    q["detected"] = (x > 0).sum(axis=1)
    q["divisor"] = f
    mat = np.log2(n + 1)
    if mat.var().sum() <= 0:
        raise ValueError("No variation available for PCA.")
    feat = mat.var().nlargest(500).index
    pca = PCA(n_components=2, svd_solver="full")
    q[["PC1", "PC2"]] = pca.fit_transform(mat[feat])
    q.to_csv(out / "samples.csv", index_label="sample")
    n.T.to_csv(out / "normalized.csv", index_label="gene")
    res.to_csv(out / "genes.csv", index_label="gene")
    pd.DataFrame(
        {"total": x.sum(), "retained": keep, "pca": x.columns.isin(feat)}
    ).to_csv(out / "filter.csv", index_label="gene")
    if d["assay"] == "single_cell":
        x.T.to_csv(out / "pseudobulk.csv", index_label="gene")
    met = {
        "features_retained": int(keep.sum()),
        "pca_percent": (100 * pca.explained_variance_ratio_).tolist(),
        "normalization": "DESeq2 size factors"
        if infer
        else "counts per million retained reads",
        "model": infer,
    }
    if infer:
        met.update(
            tested=int(ok.sum()),
            higher=int((res.passes & (res.log2FoldChange > 0)).sum()),
            lower=int((res.passes & (res.log2FoldChange < 0)).sum()),
        )
    write(out / "metrics.json", met)
    return q, res, n, met
