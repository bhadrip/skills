"""Read only a study's named inputs. Each approval binds the actual bytes and plan."""

import csv
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

VERSION = "0.1.0"


def digest(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(p, x):
    p.write_text(json.dumps(x, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def file(root, name, mb=250):
    p = root / name
    if not p.is_file() or p.is_symlink() or p.stat().st_size > mb * 1000000:
        raise ValueError(
            f"Supply a regular {name} file under {mb} MB in the study folder."
        )
    return p


def safe(values):
    return all(
        isinstance(v, str) and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9._ +:/-]{0,127}", v)
        for v in values
    )


def validate_values(a):
    if (
        not np.issubdtype(a.dtype, np.number)
        or not np.isfinite(a).all()
        or (a < 0).any()
        or (a > 2**31 - 1).any()
        or not (a == np.floor(a)).all()
    ):
        raise ValueError("Provide finite, nonnegative, untransformed integer counts.")


def load(root):
    d = read(file(root, "study.json", 1))
    keys = [
        "organism",
        "tissue",
        "assay",
        "question",
        "reference",
        "comparison",
        "counts",
        "independence",
        "model_access",
    ]
    if not isinstance(d, dict):
        raise ValueError("study.json must contain one object.")
    missing = [k for k in keys if not isinstance(d.get(k), str) or not d[k].strip()]
    if missing:
        raise ValueError(
            "Ask the researcher for "
            + ", ".join(missing)
            + ". See references/intake.md."
        )
    if len(d["question"]) > 2000 or any(
        len(d[k]) > 150 for k in ("tissue", "organism")
    ):
        raise ValueError("Shorten the question or study labels.")
    if d["counts"] != "untransformed":
        raise ValueError(
            "Which layer contains untransformed counts? Normalized values require another method."
        )
    if d["assay"] not in ("bulk", "single_cell"):
        raise ValueError("Is the assay bulk or single_cell?")
    if d["model_access"] not in ("summaries", "local_only"):
        raise ValueError(
            "Can aggregate summaries be sent to the assistant? Use summaries or local_only."
        )
    if d["independence"] not in ("independent", "unknown", "reported_replicates"):
        raise ValueError(
            "Are these independent biological units? Use independent, unknown or reported_replicates."
        )
    ref, case = d["reference"], d["comparison"]
    if ref == case or not safe([ref, case]):
        raise ValueError("Choose distinct, simple reference and comparison labels.")
    m = pd.read_csv(file(root, "samples.csv", 2), dtype=str, keep_default_na=False)
    with (root / "samples.csv").open(encoding="utf-8-sig", newline="") as stream:
        labels = next(csv.reader(stream))
    if len(set(labels)) != len(labels):
        raise ValueError("Remove duplicate columns from samples.csv.")
    m = m.loc[:, m.columns.isin(["sample", "condition", "unit", "batch", "geo"])]
    required = ["sample", "condition", "unit", "batch"]
    if not set(required) <= set(m) or not all(safe(m[k]) for k in required):
        raise ValueError(
            "Provide sample, condition, unit and batch. Label unknown units or batches unknown."
        )
    if m["sample"].duplicated().any() or set(m.condition) != {ref, case}:
        raise ValueError(
            "Provide one row per sample and exactly the two requested groups. Review all unmatched labels."
        )
    if len(m) > 250:
        raise ValueError("Over 250 samples. Request a separate resource review.")
    if m.loc[m.unit != "unknown", "unit"].duplicated().any():
        raise ValueError(
            "Repeated biological units detected. A paired or technical-repeat design requires review."
        )
    if (m.unit == "unknown").any() and d["independence"] != "unknown":
        raise ValueError(
            "Confirm the biological unit IDs or set independence to unknown."
        )
    m = m.set_index("sample")
    files = ["samples.csv", "study.json"]
    if (root / "source.json").exists():
        files.append(file(root, "source.json", 1).name)
    if d["assay"] == "bulk":
        p = file(root, "counts.csv")
        files.append(p.name)
        with p.open(encoding="utf-8-sig", newline="") as f:
            header = next(csv.reader(f))
        if (
            header[0] != "gene"
            or len(set(header)) != len(header)
            or set(header[1:]) != set(m.index)
        ):
            raise ValueError(
                "First column must be gene. Match every sample ID exactly once in counts.csv and samples.csv."
            )
        x = pd.read_csv(p, keep_default_na=False, dtype={"gene": str}).set_index("gene")
        if (
            x.shape[1] != len(m)
            or list(x.columns) != header[1:]
            or x.index.name != "gene"
        ):
            raise ValueError("Malformed count table.")
        x = x.loc[:, m.index].T
    else:
        import anndata as ad

        pop = d.get("population")
        if not isinstance(pop, str) or not pop.strip():
            raise ValueError("Which reviewed cell_type should be compared?")
        p = file(root, "cells.h5ad", 500)
        files.append(p.name)
        import h5py

        with h5py.File(p, "r") as f:
            g = f.get("layers/counts")
            if (
                g is None
                or not isinstance(g, h5py.Group)
                or g.attrs.get("encoding-type") not in ("csr_matrix", "csc_matrix")
                or g["data"].size > 100000000
            ):
                raise ValueError(
                    "Provide a sparse integer counts layer under 100M stored values."
                )
        a = ad.read_h5ad(p, backed="r")
        try:
            if (
                not {"sample", "cell_type"} <= set(a.obs)
                or a.obs_names.has_duplicates
                or set(a.obs["sample"]) != set(m.index)
            ):
                raise ValueError(
                    "Review cell IDs and sample / cell_type annotations in obs and the sample sheet."
                )
            counts = a.layers["counts"]
            validate_values(counts.data)
            rows = []
            for s in m.index:
                mask = ((a.obs["sample"] == s) & (a.obs.cell_type == pop)).to_numpy()
                if mask.sum() < 10:
                    raise ValueError(
                        "At least one sample has fewer than 10 selected cells. Review population coverage."
                    )
                rows.append(np.asarray(counts[mask].sum(axis=0)).ravel())
                m.loc[s, "cells"] = int(mask.sum())
            x = pd.DataFrame(rows, index=m.index, columns=a.var_names)
        finally:
            a.file.close()
    if x.columns.has_duplicates or not safe(x.columns) or len(x.columns) < 2:
        raise ValueError("Check for missing, duplicated or invalid gene identifiers.")
    validate_values(x.to_numpy())
    if (x.sum(axis=1) == 0).any():
        raise ValueError("At least one library has no counts. Review the file mapping.")
    if "unknown" in set(m.batch) and m.batch.nunique() > 1:
        raise ValueError("Some batch labels are missing. Clarify the batch mapping.")
    batches = pd.get_dummies(m.batch, drop_first=True, dtype=float).to_numpy()
    design = np.column_stack(
        [np.ones(len(m)), batches, (m.condition == case).to_numpy(dtype=float)]
    )
    if np.linalg.matrix_rank(design) < design.shape[1]:
        raise ValueError(
            "Batch and group cannot be separated. Clarify the design before comparing."
        )
    infer = (
        d["independence"] != "unknown"
        and m.condition.value_counts().min() >= 3
        and len(m) - design.shape[1] >= 3
    )
    z = x.loc[:, x.sum(axis=0) >= 10]
    if z.shape[1] < (100 if infer else 2) or (z.sum(axis=1) == 0).any():
        raise ValueError(
            "Insufficient genes or a zero library after filtering. Review the full untransformed matrix."
        )
    mode = "exploratory_model" if infer else "descriptive_only"
    plan = dict(
        version=VERSION,
        files={n: digest(root / n) for n in files},
        mode=mode,
        assay=d["assay"],
        model_access=d["model_access"],
        samples=len(m),
        features=x.shape[1],
        groups=m.condition.value_counts().to_dict(),
        comparison=case,
        reference=ref,
        batch_adjusted=bool(batches.shape[1] and infer),
        independence=d["independence"],
        batch_known="unknown" not in set(m.batch),
    )
    if d["model_access"] == "summaries":
        plan.update(
            question=d["question"],
            organism=d["organism"],
            tissue=d["tissue"],
            population=d.get("population"),
            limitations=d.get("limitations", ""),
        )
    plan["code"] = {
        p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))
    }
    lock = Path(__file__).resolve().parents[1] / "uv.lock"
    if lock.exists():
        plan["dependencies"] = digest(lock)
    plan["symbols"] = digest(
        Path(__file__).resolve().parents[1] / "references" / "mouse.tsv"
    )
    plan["approval"] = hashlib.sha256(
        json.dumps(plan, sort_keys=True).encode()
    ).hexdigest()
    return plan, d, m, x.astype("int64")


def inspect(root):
    try:
        p, d, _, _ = load(root)
        if p["model_access"] == "local_only":
            return {
                "state": "ready",
                "approval": p["approval"],
                "mode": p["mode"],
                "disclosure": "Local report only. No findings returned.",
            }
        return dict(state="ready", **p)
    except (ValueError, OSError, KeyError, TypeError, IndexError, StopIteration) as e:
        return {
            "state": "needs_input",
            "question": str(e)
            if type(e) == ValueError
            else "Check file formats and required fields locally.",
        }
