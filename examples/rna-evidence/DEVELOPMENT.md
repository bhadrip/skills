# Reproducing the public test

Use a checkout of the repository and [uv](https://docs.astral.sh/uv/). These commands assume a POSIX shell and begin at the repository root. The public example is the only dataset used by the integration test. Never point the replay test at private data. It launches a trusted local package as executable code.

```sh
cd rna-evidence
uv run --frozen python -m unittest discover -s tests -v
demo_dir="$(mktemp -d)"
unzip -q ../examples/rna-evidence/liver-demo.zip -d "$demo_dir"
uv run --frozen scripts/worker.py inspect "$demo_dir/liver-demo"
uv run --frozen scripts/worker.py verify "$demo_dir/liver-demo" 99474fddb6dd492a
uv run --frozen python tests/replay.py ../examples/rna-evidence/rna-evidence.mcpb "$demo_dir/liver-demo/rna-runs/99474fddb6dd492a"
```

The integration test unpacks the extension, expands its manifest settings and connects over stdio. It checks the public plan, exercises all five MCP tools and compares seven files by SHA-256. It deliberately changes a temporary copy to confirm rejection. The test uses a separate virtual environment and deletes its temporary folder. The original extracted example remains in demo_dir. Exact comparisons can fail across platforms or library versions. Review numeric differences and PCA signs along with the plan and environment.

To prepare a fresh matrix from GEO, run `uv run --frozen scripts/demo.py "$demo_dir/from-geo"`. It verifies the compressed source SHA-256 before selecting columns. Compare the four resulting files with the bundled input. The [skill](../../rna-evidence/SKILL.md) describes how to inspect a new study and submit a run.

To build a trusted local copy, use the [MCPB CLI](https://github.com/modelcontextprotocol/mcpb) from the repository root.

```sh
npx --yes @anthropic-ai/mcpb@2.1.2 validate rna-evidence/manifest.json
npx --yes @anthropic-ai/mcpb@2.1.2 pack rna-evidence /tmp/rna-evidence.mcpb
```

If a desktop client cannot load a uv extension, use its local MCP configuration with the equivalent fields below. Merge into the existing configuration and replace the absolute path placeholders. Follow [the local MCP server guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers). Restart the client after updating its config.

```json
{
  "mcpServers": {
    "rna-evidence": {
      "command": "/absolute/path/to/uv",
      "args": ["run", "--frozen", "--directory", "/absolute/path/to/rna-evidence", "scripts/server.py"],
      "env": {"RNA_STUDY": "/absolute/path/to/liver-demo"}
    }
  }
}
```

Keep private studies and run folders outside this public repository. The demonstration ZIP includes the original inputs, comparison digest, software hashes, tables, diagnostic figures and report. Hashes detect drift against a trusted reference and do not prove the identity of an approver. The approval step is a conversation with the researcher. The worker does not implement authentication.
