import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import worker as w


class Study(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.d = dict(
            question="Compare groups",
            organism="Example",
            tissue="liver",
            reference="A",
            comparison="B",
            assay="bulk",
            independence="unknown",
            counts="untransformed",
            model_access="summaries",
        )
        self.meta = pd.DataFrame(
            dict(
                sample=list("abcd"),
                condition=list("AABB"),
                unit=list("abcd"),
                batch=["unknown"] * 4,
            )
        )
        self.x = pd.DataFrame(
            [[18, 12, 110, 89], [30, 56, 31, 25], [31, 25, 29, 15], [0, 0, 0, 1]],
            index=["01", "02", "g3", "g4"],
            columns=list("abcd"),
        )
        self.save()

    def save(self):
        w.write(self.r / "study.json", self.d)
        self.meta.to_csv(self.r / "samples.csv", index=False)
        self.x.to_csv(self.r / "counts.csv", index_label="gene")

    def test_missing(self):
        for key in [
            "organism",
            "tissue",
            "question",
            "reference",
            "comparison",
            "independence",
            "model_access",
        ]:
            w.write(
                self.r / "study.json", {k: v for k, v in self.d.items() if k != key}
            )
            self.assertIn(key, w.inspect(self.r)["question"])
        self.assertFalse((self.r / "rna-runs").exists())

    def test_incomplete(self):
        (self.r / "samples.csv").unlink()
        self.assertEqual(w.inspect(self.r)["state"], "needs_input")

    def test_bad_counts(self):
        for v in [0.5, -1, np.inf]:
            self.x = self.x.astype(float)
            self.x.iloc[0, 0] = v
            self.save()
            self.assertEqual(w.inspect(self.r)["state"], "needs_input")

    def test_labels(self):
        self.meta.loc[0, "sample"] = "X"
        self.save()
        self.assertEqual(w.inspect(self.r)["state"], "needs_input")

    def test_batch(self):
        self.meta["batch"] = self.meta.condition
        self.save()
        self.assertIn("Batch", w.inspect(self.r)["question"])

    def test_repeats(self):
        self.meta.loc[1, "unit"] = "a"
        self.save()
        self.assertIn("Repeated", w.inspect(self.r)["question"])

    def test_stale(self):
        key = w.inspect(self.r)["approval"]
        self.x.iloc[0, 0] += 1
        self.save()
        with self.assertRaises(ValueError):
            w.reserve(self.r, key)

    def test_confinement(self):
        with self.assertRaises(ValueError):
            w.location(self.r, "../elsewhere")

    def run_local(self):
        p = w.inspect(self.r)
        self.assertEqual(p["mode"], "descriptive_only")
        out = w.reserve(self.r, p["approval"])
        w.queued(out)
        self.assertTrue((out / "report.html").exists())
        self.assertNotIn("padj", pd.read_csv(out / "genes.csv").columns)
        return out

    def test_tamper(self):
        out = self.run_local()
        self.assertEqual(w.verify(out)["result"], "passed")
        self.assertIn("observations", w.findings(self.r, out.name))
        (out / "genes.csv").write_text("corrupt")
        with self.assertRaises(ValueError):
            w.verify(out)

    def test_local_only(self):
        self.d["model_access"] = "local_only"
        self.save()
        self.assertNotIn("question", w.inspect(self.r))
        out = self.run_local()
        self.assertEqual(w.findings(self.r, out.name)["state"], "local_only")

    def test_single_cell(self):
        import anndata as ad
        from scipy.sparse import csr_matrix

        self.d.update(assay="single_cell", population="Epithelial")
        self.save()
        obs = pd.DataFrame(
            {
                "cell_type": ["Epithelial"] * 40 + ["Other"] * 4,
                "sample": list("abcd") * 11,
            },
            index=["cell" + str(i) for i in range(44)],
        )
        x = np.tile(self.x.values.T, (11, 1))
        a = ad.AnnData(X=csr_matrix(x), obs=obs)
        a.var_names = self.x.index
        a.layers["counts"] = a.X.copy()
        a.write_h5ad(self.r / "cells.h5ad")
        out = self.run_local()
        np.testing.assert_array_equal(
            pd.read_csv(out / "pseudobulk.csv", index_col=0).values, 10 * self.x.values
        )


if __name__ == "__main__":
    unittest.main()
