"""Build and verify the B5 Seal Manifest (Option B, 7 frozen files)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "formations" / "ocma-adaptive-routing" / "B5_SEAL_MANIFEST.json"
POWER_AUDIT_PATH = REPO_ROOT / "evidence" / "ocma2_routing" / "c6_option1_joint_power_audit.json"
C5_BANK_PATH = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"

FROZEN_REL_PATHS = (
    "cases/ocma2_routing/w8_canonical.py",
    "cases/ocma2_routing/complexity.py",
    "cases/ocma2_routing/router.py",
    "cases/ocma2_routing/stats_audit.py",
    "cases/ocma2_routing/tasks_c5_confirmatory.json",
    "formations/ocma-adaptive-routing/EVAL_PROTOCOL.md",
    "formations/ocma-adaptive-routing/README.md",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest() -> dict:
    frozen_hashes = {}
    for rel in FROZEN_REL_PATHS:
        fp = REPO_ROOT / rel
        if not fp.exists():
            raise FileNotFoundError(f"Missing frozen file: {fp}")
        frozen_hashes[rel] = _sha256_file(fp)

    safeguards = {}
    if POWER_AUDIT_PATH.exists():
        pa = json.loads(POWER_AUDIT_PATH.read_text(encoding="utf-8"))
        safeguards = pa.get("option_b_safeguards", {})

    c5_meta = {}
    if C5_BANK_PATH.exists():
        bank = json.loads(C5_BANK_PATH.read_text(encoding="utf-8"))
        c5_meta = {
            "k_tasks": bank.get("k_tasks", 108),
            "repetitions": bank.get("repetitions", 2),
            "tasks_sha256": bank.get("tasks_sha256"),
        }

    manifest = {
        "schema_version": "ocma2_b5_seal_manifest_v1",
        "seal_stage": "B5_PRE_SEAL_PACKAGE_READY",
        "design_option": "Option_B",
        "k_tasks": c5_meta.get("k_tasks", 108),
        "repetitions": c5_meta.get("repetitions", 2),
        "tasks_sha256": c5_meta.get("tasks_sha256"),
        "tasks_sha256_kind": "canonical_json_tasks_list",
        "primary_contrast": "R_comp vs D2*",
        "secondary_arms": ["R_ast", "D0"],
        "low_cost_baseline": "A2",
        "delta_p": 0.08,
        "delta_s1": 0.03,
        "safety_scope": "relative noninferiority vs D2* (NOT absolute safety)",
        "audit_fraction": 0.35,
        "audit_seed": 20261204,
        "expected_cost_usd": 31.66,
        "frozen_files": frozen_hashes,
        "option_b_safeguards": safeguards,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Missing manifest: {MANIFEST_PATH}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    expected = manifest.get("frozen_files", {})
    mismatches = []
    if set(expected.keys()) != set(FROZEN_REL_PATHS):
        mismatches.append(
            {
                "path": "__keys__",
                "expected": sorted(FROZEN_REL_PATHS),
                "actual": sorted(expected.keys()),
            }
        )
    for rel in FROZEN_REL_PATHS:
        fp = REPO_ROOT / rel
        if not fp.exists():
            mismatches.append({"path": rel, "error": "missing"})
            continue
        actual = _sha256_file(fp)
        if expected.get(rel) != actual:
            mismatches.append({"path": rel, "expected": expected.get(rel), "actual": actual})
    if C5_BANK_PATH.exists():
        bank = json.loads(C5_BANK_PATH.read_text(encoding="utf-8"))
        recomputed_tasks_sha = hashlib.sha256(
            json.dumps(bank["tasks"], sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if manifest.get("tasks_sha256") != recomputed_tasks_sha:
            mismatches.append(
                {
                    "path": "tasks_sha256",
                    "expected": manifest.get("tasks_sha256"),
                    "actual": recomputed_tasks_sha,
                }
            )
    return {
        "manifest_path": str(MANIFEST_PATH),
        "verified": len(mismatches) == 0,
        "checked_count": len(FROZEN_REL_PATHS),
        "mismatches": mismatches,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    if args.verify:
        res = verify_manifest()
        print(json.dumps(res, indent=2))
        if not res["verified"]:
            raise SystemExit(1)
    else:
        m = build_manifest()
        print(json.dumps({"manifest_path": str(MANIFEST_PATH), "frozen_files": m["frozen_files"]}, indent=2))


if __name__ == "__main__":
    main()
