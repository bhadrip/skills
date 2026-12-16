"""Prepare only public GEO data. No local study files are transmitted."""

import csv
import gzip
import hashlib
import io
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE125nnn/GSE125007/suppl/GSE125007_Gene_counts.csv.gz"
EXPECTED = "7743b6658bbaf84dd7d7a4081421e4e2ca4cf8e56c8d77de7690b3afc3408c57"


def prepare(folder, raw=None):
    if raw is None:
        with urllib.request.urlopen(URL, timeout=60) as f:
            raw = f.read(5000000)
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("The source changed. Check the GEO release before proceeding.")
    folder.mkdir(parents=True, exist_ok=False)
    groups = {"24hrs": 3561054, "96hrs": 3561082}
    names = [f"{time}WT_{i + 1}" for time in groups for i in range(3)]
    reader = csv.reader(io.StringIO(gzip.decompress(raw).decode()))
    cols = next(reader)
    ids = [cols.index(s) for s in names]
    with (folder / "counts.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gene", *names])
        for row in reader:
            w.writerow([row[0]] + [row[i] for i in ids])
    with (folder / "samples.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample", "condition", "unit", "batch", "geo"])
        for time, first in groups.items():
            for i in range(3):
                s = f"{time}WT_{i + 1}"
                w.writerow([s, time, s, "unknown", "GSM" + str(first + i)])
    design = {
        "question": "How does whole-liver expression differ between 96 and 24 hours after partial hepatectomy in wild-type mice?",
        "organism": "Mus musculus",
        "tissue": "whole liver",
        "assay": "bulk",
        "counts": "untransformed",
        "reference": "24hrs",
        "comparison": "96hrs",
        "independence": "reported_replicates",
        "model_access": "summaries",
        "source": "GSE125007",
        "limitations": "The time groups contain three reported replicates each. Animal independence is assumed for exploratory tests. Batch is unknown. No pre-injury control is used. Whole-tissue expression also reflects cell composition.",
    }
    (folder / "study.json").write_text(json.dumps(design, indent=2) + "\n")
    (folder / "source.json").write_text(
        json.dumps(
            dict(
                url=URL,
                sha256=EXPECTED,
                included=names,
                excluded=[s for s in cols[1:] if s not in names],
                reason="Only the six WT samples at 24 and 96 hours enter this prespecified comparison. No ambiguous baseline or 40-hour columns were relabeled.",
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
