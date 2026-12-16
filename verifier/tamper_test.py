#!/usr/bin/env python3
"""CAIN-42 MERT-2 — 8-Vector Tamper Detection Test Suite (Read-Only by Default)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_verifier(target_dir: Path) -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, "-I", "-B", str(target_dir / "verifier" / "verify_mert2_offline.py"), str(target_dir)],
        capture_output=True, text=True,
    )
    return r.returncode, r.stdout + r.stderr


def make_copy(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "tmp_disk", ".git", "publish"))


def main() -> None:
    base_tmp = ROOT / "tmp_disk" / "tamper_tests"
    if base_tmp.exists():
        shutil.rmtree(base_tmp)
    base_tmp.mkdir(parents=True, exist_ok=True)

    clean_dir = base_tmp / "clean"
    make_copy(ROOT, clean_dir)
    rc, out = run_verifier(clean_dir)
    if rc != 0:
        print("CLEAN VERIFICATION FAILED:\n", out)
        shutil.rmtree(base_tmp, ignore_errors=True)
        sys.exit(1)

    results = []

    def test_tamper(tid: str, mutate_fn):
        tdir = base_tmp / tid
        make_copy(ROOT, tdir)
        mutate_fn(tdir)
        rc_t, out_t = run_verifier(tdir)
        fail_lines = [l for l in out_t.splitlines() if "[FAIL]" in l]
        results.append({"id": tid, "caught": rc_t != 0, "fail_signals": fail_lines[:3]})
        shutil.rmtree(tdir, ignore_errors=True)

    test_tamper("TAMPER-01_frozen_engine_modified", lambda d: (d / "engine" / "mert2_engine.py").write_text((d / "engine" / "mert2_engine.py").read_text() + "\n# tamper\n"))

    def t2(d: Path):
        p = d / "raw" / "mert2_raw_evaluations.jsonl"
        lines = p.read_text().splitlines()
        for i, ln in enumerate(lines):
            r = json.loads(ln)
            if r["seed"] == 201 and r["status"] == 0:
                r["status"] = 1
                lines[i] = json.dumps(r, separators=(",", ":"))
                break
        p.write_text("\n".join(lines) + "\n")
    test_tamper("TAMPER-02_fake_raw_solve_status", t2)

    def t3(d: Path):
        p = d / "raw" / "mert2_raw_evaluations.jsonl"
        lines = p.read_text().splitlines()
        for i, ln in enumerate(lines):
            r = json.loads(ln)
            if r["seed"] == 201 and r["domain"] == "ModArithDSL" and r["status"] == 1:
                r["expanded_ast"] = "(neg x)"
                lines[i] = json.dumps(r, separators=(",", ":"))
                break
        p.write_text("\n".join(lines) + "\n")
    test_tamper("TAMPER-03_forged_modarith_ast", t3)

    def t4(d: Path):
        p = d / "experiments" / "MERT2_STATISTICAL_AUDIT.json"
        obj = json.loads(p.read_text())
        obj["primary_hypotheses"][0]["p_holm"] = 0.0000001
        p.write_text(json.dumps(obj, indent=2))
    test_tamper("TAMPER-04_forged_p_holm", t4)

    def t5(d: Path):
        p = d / "experiments" / "MERT2_STATISTICAL_AUDIT.json"
        obj = json.loads(p.read_text())
        obj["scientific_status"]["independent_external_replications"] = 2
        p.write_text(json.dumps(obj, indent=2))
    test_tamper("TAMPER-05_forged_external_replications", t5)

    def t6(d: Path):
        p = d / "governor" / "receipts.jsonl"
        lines = p.read_text().splitlines()
        r = json.loads(lines[0])
        r["actor"] = "FORGED"
        lines[0] = json.dumps(r, sort_keys=True)
        p.write_text("\n".join(lines) + "\n")
    test_tamper("TAMPER-06_forged_mcpgate_receipt", t6)

    test_tamper("TAMPER-07_posthoc_preregistration_edit", lambda d: (d / "experiments" / "PREREGISTRATION.md").write_text((d / "experiments" / "PREREGISTRATION.md").read_text() + "\nPost-hoc edit!\n"))

    def t8(d: Path):
        p = d / "adversarial" / "MERT2_ADVERSARIAL_RESULTS.json"
        obj = json.loads(p.read_text())
        obj["all_passed"] = False
        p.write_text(json.dumps(obj, indent=2))
    test_tamper("TAMPER-08_failed_adversarial_suite", t8)

    shutil.rmtree(base_tmp, ignore_errors=True)
    caught_n = sum(1 for r in results if r["caught"])
    report = {"total_tamper_vectors": len(results), "caught": caught_n, "all_caught": caught_n == len(results), "vectors": results}
    if "--write" in sys.argv:
        (ROOT / "verifier" / "MERT2_TAMPER_RESULTS.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"MERT-2 TAMPER SUITE: {caught_n}/{len(results)} CAUGHT")
    for r in results:
        print(f"  [{'PASS' if r['caught'] else 'FAIL'}] {r['id']} -> {r['fail_signals']}")
    sys.exit(0 if caught_n == len(results) else 1)


if __name__ == "__main__":
    main()
