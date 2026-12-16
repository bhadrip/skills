"""Run a trusted, locally built extension against the public example through stdio."""

import asyncio
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

FILES = [
    "genes.csv",
    "metrics.json",
    "findings.json",
    "normalized.csv",
    "filter.csv",
    "samples.csv",
    "leave_one_out.csv",
]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


async def replay(package, reference, tmp):
    ext = tmp / "extension"
    with zipfile.ZipFile(package) as z:
        z.extractall(ext)
    study = tmp / "study"
    shutil.copytree(reference / "input", study)
    assert json.loads((study / "study.json").read_text())["source"] == "GSE125007"
    config = json.loads((ext / "manifest.json").read_text())["server"]["mcp_config"]

    def expand(v):
        return v.replace("${__dirname}", str(ext)).replace(
            "${user_config.study}", str(study)
        )

    env = {**os.environ, **{k: expand(v) for k, v in config["env"].items()}}
    env.pop("UV_PROJECT_ENVIRONMENT", None)
    env.pop("VIRTUAL_ENV", None)
    server = StdioServerParameters(
        command=config["command"], args=[expand(a) for a in config["args"]], env=env
    )
    async with stdio_client(server) as io, ClientSession(*io) as client:
        await client.initialize()

        async def call(name, **args):
            r = await client.call_tool(name, args)
            assert not r.isError, r.content
            return json.loads(r.content[0].text)

        tools = sorted(t.name for t in (await client.list_tools()).tools)
        assert len(tools) == 5
        assert (await client.get_prompt("review_study")).messages
        sheet = study / "samples.csv"
        sheet.rename(study / "held")
        assert (await call("inspect_study"))["state"] == "needs_input"
        (study / "held").rename(sheet)
        plan = await call("inspect_study")
        assert (
            plan["approval"]
            == json.loads((reference / "plan.json").read_text())["approval"]
        )
        assert (await call("start_analysis", approval="invalid"))["state"] == "error"
        job = await call("start_analysis", approval=plan["approval"])
        run = job["run"]
        for _ in range(240):
            status = await call("run_status", run_id=run)
            if status["state"] in ("complete", "failed", "interrupted"):
                break
            await asyncio.sleep(1)
        assert status["state"] == "complete", status
        assert (await call("check_evidence", run_id=run))["result"] == "passed"
        findings = await call("read_findings", run_id=run)
        out = study / "rna-runs" / run
        checks = {n: sha(out / n) for n in FILES}
        assert all(h == sha(reference / n) for n, h in checks.items())
        assert findings["observations"] == json.loads(
            (reference / "findings.json").read_text()
        )
        config_path = study / "study.json"
        cfg = json.loads(config_path.read_text())
        cfg["model_access"] = "local_only"
        config_path.write_text(json.dumps(cfg))
        assert (await call("read_findings", run_id=run))["state"] == "local_only"
        (out / "genes.csv").write_text("changed")
        assert (await call("check_evidence", run_id=run))["state"] == "error"
        print(
            json.dumps(
                dict(
                    reference_run=reference.name,
                    extension_run=run,
                    extension_sha256=sha(package),
                    plan=plan["approval"],
                    tools=tools,
                    seconds_worker=status["seconds"],
                    same_sha256=checks,
                    observations=len(findings["observations"]),
                    checks=[
                        "missing sheet",
                        "stale approval",
                        "evidence verification",
                        "model access revoked",
                        "tamper detected",
                    ],
                    scope="Same computer, separate environments. The MCP client launched the unpacked extension. The Desktop UI was not exercised.",
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(
            replay(
                Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder)
            )
        )
