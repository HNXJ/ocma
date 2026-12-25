"""Run a method/*.js workflow script against a stub that plays its agents."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run_js(tmp_path):
    """run_js(script name, stub source, *arguments) -> the JSON the stub prints. The stub sees `files` and `cliArgs`."""

    def run(script: str, stub_source: str, *arguments: str) -> dict:
        node, deno = shutil.which("node"), shutil.which("deno")
        if node:
            # An ES module, as for deno: the stubs await at top level, which CommonJS refuses.
            head = "import files from 'node:fs'; const cliArgs = process.argv.slice(2);\n"
            stub, cmd = tmp_path / "stub.mjs", [node]
        elif deno:
            head = "import files from 'node:fs'; const cliArgs = Deno.args;\n"
            stub, cmd = tmp_path / "stub.mjs", [deno, "run", "--quiet", "--allow-read"]
        else:
            pytest.skip("no JavaScript runtime (node or deno) on PATH")
        stub.write_text(head + stub_source, encoding="utf-8")
        done = subprocess.run([*cmd, str(stub), str(ROOT / "method" / script), *arguments],
                              capture_output=True, text=True, timeout=60)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    return run
