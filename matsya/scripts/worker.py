"""Local queue and command line, shared by the skill and Desktop."""

import os

for var in [
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
]:
    os.environ[var] = "1"
import argparse
import importlib.metadata as packages
import json
import platform
import re
import shutil
import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

from intake import digest, inspect, load, read, write

HERE = Path(__file__).resolve().parent


def location(root, run):
    if not re.fullmatch("[0-9a-f]{16}", run):
        raise ValueError("Invalid run ID.")
    for p in (root / "rna-runs", root / "rna-runs" / run):
        if p.is_symlink():
            raise ValueError("Use a real output directory.")
    return root / "rna-runs" / run


def record(out, state, **kw):
    tmp = out / "state.tmp"
    write(
        tmp,
        dict(
            state=state, run=out.name, pid=os.getpid(), updated=int(time.time()), **kw
        ),
    )
    tmp.replace(out / "state.json")


def reserve(root, token):
    plan, *_ = load(root)
    if token != plan["approval"]:
        raise ValueError("Study or software changed. Inspect and confirm the new plan.")
    out = location(root, uuid.uuid4().hex[:16])
    out.mkdir(mode=0o700, parents=True)
    inp = out / "input"
    inp.mkdir()
    for name, h in plan["files"].items():
        if (root / name).is_symlink():
            raise ValueError("Source changed.")
        shutil.copyfile(root / name, inp / name)
        if digest(inp / name) != h:
            raise ValueError("Source changed while copying.")
    write(out / "plan.json", plan)
    record(out, "queued")
    return out


def table_check(out):
    import numpy as np
    import pandas as pd

    p = read(out / "plan.json")
    src = out / "input/counts.csv" if p["assay"] == "bulk" else out / "pseudobulk.csv"

    def frame(path):
        df = pd.read_csv(path, dtype={"gene": str}, keep_default_na=False).set_index(
            "gene"
        )
        df.index = df.index.astype(str)
        return df

    x = frame(src)
    n = frame(out / "normalized.csv")
    s = pd.read_csv(out / "samples.csv", dtype=str, keep_default_na=False).set_index(
        "sample"
    )
    g = pd.read_csv(
        out / "genes.csv",
        dtype={"gene": str},
        keep_default_na=False,
        na_values={k: [""] for k in ("pvalue", "padj", "lfcSE", "log2FoldChange")},
    ).set_index("gene")
    if set(x.index[x.sum(axis=1) >= 10]) != set(n.index) or set(n.index) != set(
        g.index
    ):
        raise ValueError("Filter mismatch")
    np.testing.assert_array_equal(x.loc[:, s.index].sum(), s.total.astype(int))
    calc = x.loc[n.index, s.index].div(s.divisor.astype(float), axis=1)
    np.testing.assert_allclose(calc, n, rtol=1e-8, atol=1e-8)
    for key in ["reference", "comparison"]:
        cols = s.index[s.condition == p[key]]
        np.testing.assert_allclose(
            calc.loc[g.index, cols].mean(axis=1), g[key + "_mean"], rtol=1e-8, atol=1e-8
        )
    case = s.index[s.condition == p["comparison"]]
    ref = s.index[s.condition == p["reference"]]
    delta = lambda left, right: (
        np.log2(calc.loc[g.index, left].mean(axis=1) + 1)
        - np.log2(calc.loc[g.index, right].mean(axis=1) + 1)
    )
    np.testing.assert_allclose(delta(case, ref), g.display_delta, atol=1e-8)
    if min(len(case), len(ref)) >= 2:
        loo = frame(out / "leave_one_out.csv").loc[g.index]
        for k in s.index:
            np.testing.assert_allclose(
                delta(case[case != k], ref[ref != k]), loo[k], atol=1e-8
            )
        if not np.array_equal(
            np.sign(loo).eq(np.sign(g.display_delta), axis=0).all(axis=1), g.stable_sign
        ):
            raise ValueError("Omission check disagrees.")
    c = read(out / "findings.json")
    for entry in c:
        for name in entry["evidence"]:
            if (
                out.resolve() not in (out / name).resolve().parents
                or not (out / name).is_file()
            ):
                raise ValueError("Evidence missing")
        if "gene" in entry:
            np.testing.assert_allclose(
                g.loc[entry["gene"], entry["metric"]], entry["estimate"]
            )
    if "padj" in g:
        good = g.pvalue.notna()
        valid = g.loc[good, "pvalue"].sort_values()
        bh = (
            (valid * len(valid) / np.arange(1, len(valid) + 1))
            .iloc[::-1]
            .cummin()
            .iloc[::-1]
            .clip(upper=1)
        )
        np.testing.assert_allclose(bh, g.loc[bh.index, "padj"], rtol=1e-7, atol=1e-12)
        passed = (g.padj < 0.05) & (g.log2FoldChange.abs() >= 1)
        met = read(out / "metrics.json")
        if met["higher"] != int((passed & (g.log2FoldChange > 0)).sum()) or met[
            "lower"
        ] != int((passed & (g.log2FoldChange < 0)).sum()):
            raise ValueError("Result counts disagree.")
    return dict(
        result="passed",
        checks=[
            "Gene filter",
            "Sample totals",
            "Normalized values",
            "Group means",
            "Finding estimates",
            "Evidence files",
        ]
        + (["Omission effects and signs"] if min(len(case), len(ref)) >= 2 else [])
        + (["BH adjustment", "Direction totals"] if "padj" in g else []),
        limits="Checks tables and references. Does not independently refit the model, validate biology or certify publication readiness.",
    )


def hashes(out):
    return {
        p.relative_to(out).as_posix(): digest(p)
        for p in sorted(out.rglob("*"))
        if p.is_file()
        and p.name
        not in ["state.json", "state.tmp", "worker.log", "manifest.json", "failure.txt"]
    }


def verify(out):
    if any(p.is_symlink() for p in out.rglob("*")):
        raise ValueError("Symlink in result folder")
    if read(out / "manifest.json") != hashes(out):
        raise ValueError("Changed or missing evidence. Recompute from trusted inputs.")
    return table_check(out)


def execute(out):
    start = time.monotonic()
    try:
        record(out, "validating")
        p, d, m, x = load(out / "input")
        if p != read(out / "plan.json"):
            raise ValueError("Frozen input or method changed.")
        record(out, "analyzing")
        from analysis import compute
        from report import render

        q, r, n, met = compute(out, d, m, x, p)
        record(out, "rendering")
        render(out, d, m, x, p, q, r, n, met)
        write(
            out / "environment.json",
            {
                "python": platform.python_version(),
                "machine": platform.machine(),
                "packages": {
                    k: packages.version(k)
                    for k in (
                        "pydeseq2",
                        "numpy",
                        "scipy",
                        "pandas",
                        "scikit-learn",
                        "matplotlib",
                        "anndata",
                        "mcp",
                    )
                },
            },
        )
        write(out / "verification.json", table_check(out))
        write(out / "manifest.json", hashes(out))
        verify(out)
        record(out, "complete", seconds=round(time.monotonic() - start, 2))
    except Exception:
        (out / "failure.txt").write_text(traceback.format_exc())
        record(out, "failed")
        raise


def submit(root, token):
    out = reserve(root, token)
    with open(out / "worker.log", "w") as log:
        proc = subprocess.Popen(
            [sys.executable, str(HERE / "worker.py"), "_job", str(out)],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    return {"run": out.name, "state": "queued", "pid": proc.pid}


def queued(out):
    from filelock import FileLock

    record(out, "queued")
    with FileLock(str(out.parent / ".worker.lock")):
        execute(out)


def status(root, run):
    out = location(root, run)
    if (out / "state.json").is_symlink():
        raise ValueError("Invalid status file.")
    state = read(out / "state.json")
    info = {"state": state["state"], "run": run}
    if state["state"] == "complete":
        info["report"] = "rna-runs/" + run + "/report.html"
        info["seconds"] = state["seconds"]
    elif state["state"] == "failed":
        info["action"] = (
            "Review failure.txt locally. Fix the cause and start a fresh run."
        )
    elif time.time() - state["updated"] > 60:
        try:
            os.kill(int(state["pid"]), 0)
        except ProcessLookupError:
            info["state"] = "interrupted"
    return info


def findings(root, run):
    out = location(root, run)
    if status(root, run)["state"] != "complete":
        raise ValueError("Wait for completion.")
    verify(out)
    if (
        (root / "study.json").is_symlink()
        or read(out / "plan.json")["model_access"] != "summaries"
        or read(root / "study.json").get("model_access") != "summaries"
    ):
        return {"state": "local_only", "message": "Inspect the local report."}
    if digest(root / "study.json") != read(out / "plan.json")["files"]["study.json"]:
        raise ValueError("Study changed. Review the archived report locally.")
    return {
        "scope": "Computational observations only. Source and biological interpretation require review.",
        "observations": read(out / "findings.json"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["inspect", "run", "submit", "status", "findings", "verify", "_job"],
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("argument", nargs="?")
    args = parser.parse_args()
    root = args.folder.resolve(strict=True)
    cmd = args.command
    if cmd == "_job":
        queued(root)
        return
    if cmd == "inspect":
        result = inspect(root)
    else:
        if not args.argument:
            parser.error("Supply the approval digest or run ID.")
        if cmd == "run":
            out = reserve(root, args.argument)
            queued(out)
            result = status(root, out.name)
        elif cmd == "verify":
            result = verify(location(root, args.argument))
        else:
            result = {"status": status, "submit": submit, "findings": findings}[cmd](
                root, args.argument
            )
    print(json.dumps(result, indent=2))
    if result.get("state") == "needs_input":
        sys.exit(2)


if __name__ == "__main__":
    main()
