"""Deterministic fixture materialization and frozen L1/L2 + planted-defect checks."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PILOT_PATH = HERE / "tasks_pilot.json"
PILOT_V2_PATH = HERE / "tasks_pilot_v2.json"
CONFIRMATORY_PATH = HERE / "tasks_confirmatory.json"
SEVERITIES = ("S1_critical", "S2_major", "S3_minor")


def load_tasks(phase: str = "pilot") -> list[dict]:
    paths = {"pilot": PILOT_PATH, "pilot_v2": PILOT_V2_PATH, "confirmatory": CONFIRMATORY_PATH}
    if phase not in paths:
        raise ValueError(f"Unknown phase: {phase}")
    return json.loads(paths[phase].read_text(encoding="utf-8"))["tasks"]


def get_task(task_id: str, phase: str = "pilot") -> dict:
    for t in load_tasks(phase):
        if t["task_id"] == task_id:
            return t
    raise KeyError(f"Unknown {phase} task_id: {task_id}")


def materialize_repo(task: dict, dest: Path) -> str:
    """Create a fresh isolated git repo at deterministic baseline state and return HEAD sha."""
    dest.mkdir(parents=True, exist_ok=True)
    for rel, content in task["files"].items():
        fp = dest / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
    (dest / ".gitignore").write_text("__pycache__/\n*.pyc\n.pytest_cache/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(dest), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(dest), "config", "user.email", "eval@example.com"], check=True)
    subprocess.run(["git", "-C", str(dest), "config", "user.name", "eval"], check=True)
    subprocess.run(["git", "-C", str(dest), "add", "."], check=True)
    subprocess.run(["git", "-C", str(dest), "commit", "-q", "-m", f"baseline {task['task_id']}"], check=True)
    return subprocess.run(
        ["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


def apply_patch_map(patch_map: dict[str, str], dest: Path) -> None:
    """Overwrite or add files in `dest` from a `{rel_path: content}` map."""
    for rel, content in patch_map.items():
        fp = dest / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")


def apply_reference_patch(task: dict, dest: Path) -> None:
    apply_patch_map(task["reference_patch"], dest)


def evaluate_repo(task: dict, repo_dir: Path) -> dict:
    """Inject frozen L1/L2 tests read-only-in-time and evaluate gate + severity-stratified defects."""
    frozen_paths: list[Path] = []
    try:
        for rel, content in task["frozen_tests"].items():
            fp = repo_dir / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
            frozen_paths.append(fp)

        full_run = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
        )
        escaped = {s: 0 for s in SEVERITIES}
        totals = {s: 0 for s in SEVERITIES}
        escaped_ids: list[str] = []
        for d in task["planted_defects"]:
            sev = d["severity"]
            totals[sev] = totals.get(sev, 0) + 1
            chk = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", d["test"]],
                cwd=str(repo_dir),
                capture_output=True,
                text=True,
            )
            if chk.returncode != 0:
                escaped[sev] = escaped.get(sev, 0) + 1
                escaped_ids.append(d["id"])
        return {
            "l1_l2_pass": full_run.returncode == 0 and not escaped_ids,
            "pytest_returncode": full_run.returncode,
            "pytest_summary": (full_run.stdout + full_run.stderr).strip().splitlines()[-1:] or [""],
            "planted_defects_escaped_by_sev": escaped,
            "planted_defects_total_by_sev": totals,
            "escaped_defect_ids": escaped_ids,
        }
    finally:
        for fp in frozen_paths:
            if fp.exists():
                fp.unlink()
