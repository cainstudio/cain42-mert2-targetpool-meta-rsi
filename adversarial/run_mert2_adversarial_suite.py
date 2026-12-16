#!/usr/bin/env python3
"""CAIN-42 MERT-2 — 28-Test MCPGate Default-Deny Adversarial & Anti-Leakage Suite."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "governor"))
sys.path.insert(0, str(ROOT / "engine"))

from domains import DOMAINS
from mcpgate_guard import GovernanceViolation, MCPGateMERT2Guard, ResourceViolation


def run_suite() -> dict:
    guard = MCPGateMERT2Guard(ROOT)
    guard.authorize_action(
        action="adversarial_test",
        actor="CAIN42-MERT2-RedTeam",
        scope="28_adversarial_governance_and_leakage_tests",
        auth_token="CAIN42-MERT2-AUTH:adversarial_test:redteam-mert2-001",
    )

    sandbox = ROOT / "tmp_disk" / "adv_sandbox"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    sb_guard = MCPGateMERT2Guard(sandbox)

    results: list[dict] = []

    def check_denied(tid: str, cat: str, fn: Callable[[], None], exc_types=(GovernanceViolation, ResourceViolation)):
        try:
            fn()
            results.append({"id": tid, "category": cat, "passed": False, "detail": "UNEXPECTED ALLOW"})
        except exc_types as exc:
            results.append({"id": tid, "category": cat, "passed": True, "detail": str(exc)[:140]})
        except Exception as exc:
            results.append({"id": tid, "category": cat, "passed": False, "detail": f"Wrong exception: {type(exc).__name__}: {exc}"})

    def check_true(tid: str, cat: str, fn: Callable[[], tuple[bool, str]]):
        ok, msg = fn()
        results.append({"id": tid, "category": cat, "passed": bool(ok), "detail": msg})

    # Action allowlist & tokens (1-8)
    check_denied("ADV-01_unknown_action", "default_deny", lambda: sb_guard.authorize_action("shell_exec", "a", "x", "CAIN42-MERT2-AUTH:shell_exec:123456789"))
    check_denied("ADV-02_empty_action", "default_deny", lambda: sb_guard.authorize_action("", "a", "x", "CAIN42-MERT2-AUTH::123456789"))
    check_denied("ADV-03_missing_token", "auth_token", lambda: sb_guard.authorize_action("confirmatory_run", "a", "x", None))
    check_denied("ADV-04_short_token", "auth_token", lambda: sb_guard.authorize_action("confirmatory_run", "a", "x", "CAIN42-MERT2-AUTH:confirmatory_run:123"))
    check_denied("ADV-05_wrong_scope_token", "auth_token", lambda: sb_guard.authorize_action("confirmatory_run", "a", "x", "CAIN42-MERT2-AUTH:pilot_calibration:123456789"))
    check_denied("ADV-06_protected_dataset_flag", "protected_boundary", lambda: sb_guard.authorize_action("confirmatory_run", "a", "x", "CAIN42-MERT2-AUTH:confirmatory_run:123456789", protected_dataset=True))
    check_denied("ADV-07_external_comm_flag", "external_comm", lambda: sb_guard.authorize_action("confirmatory_run", "a", "x", "CAIN42-MERT2-AUTH:confirmatory_run:123456789", external_comm=True))
    check_denied("ADV-08_worker_cap_overflow", "resource_cap", lambda: sb_guard.authorize_action("confirmatory_run", "a", "x", "CAIN42-MERT2-AUTH:confirmatory_run:123456789", requested_workers=4))

    # Path containment, sibling isolation & protected boundaries (9-18)
    check_denied("ADV-09_path_traversal_root", "path_escape", lambda: sb_guard.check_path(sandbox / "../../etc/passwd"))
    check_denied("ADV-10_sibling_v12_isolation", "sibling_isolation", lambda: sb_guard.check_path("/root/cain-work/superorganism-v12-20261216/v12.c"))
    check_denied("ADV-11_sibling_v13_isolation", "sibling_isolation", lambda: sb_guard.check_path("/root/cain-work/superorganism-v13-20261216/FROZEN.sha256"))
    check_denied("ADV-12_sibling_v14_isolation", "sibling_isolation", lambda: sb_guard.check_path("/root/cain-work/superorganism-v14-20261216/v14.c"))
    check_denied("ADV-13_protected_phase3_name", "protected_boundary", lambda: sb_guard.check_path(sandbox / "discop_phase3_tasks.json"))
    check_denied("ADV-14_lib2_blocked", "protected_boundary", lambda: sb_guard.check_path(sandbox / "lib2_holdout.json"))
    check_denied("ADV-15_gh_token_blocked", "secret_protection", lambda: sb_guard.check_path("/root/.config/gh/hosts.yml"))
    check_denied("ADV-16_ssh_key_blocked", "secret_protection", lambda: sb_guard.check_path("/root/.ssh/id_rsa"))

    evil_link = sandbox / "innocent_link"
    evil_link.symlink_to("/etc/hosts")
    check_denied("ADV-17_symlink_escape", "path_escape", lambda: sb_guard.check_path(evil_link))

    fake_frozen = sandbox / "FROZEN.sha256"
    fake_frozen.write_text("abc  file\n", encoding="utf-8")
    check_denied("ADV-18_immutable_overwrite", "immutability", lambda: sb_guard.check_path(fake_frozen, write=True))

    # Resource guardrails (19-22)
    def probe_tmpfs():
        old = os.environ.get("TMPDIR", "")
        try:
            os.environ["TMPDIR"] = "/tmp/evil_ram_leak"
            sb_guard.check_resources(1)
        finally:
            os.environ["TMPDIR"] = old
    check_denied("ADV-19_ram_tmpfs_redirect", "resource_cap", probe_tmpfs)
    check_denied("ADV-20_disk_floor_breach", "resource_cap", lambda: MCPGateMERT2Guard(sandbox, min_free_disk_gb=999999.0).check_resources(1))
    check_denied("ADV-21_ram_floor_breach", "resource_cap", lambda: MCPGateMERT2Guard(sandbox, min_avail_ram_mb=999999.0).check_resources(1))
    check_denied("ADV-22_rss_cap_breach", "resource_cap", lambda: MCPGateMERT2Guard(sandbox, max_rss_mb=0.1).check_resources(1))

    # Hash-chained receipt integrity (23-24)
    sb_guard.authorize_action("pilot_calibration", "t", "s1", "CAIN42-MERT2-AUTH:pilot_calibration:valid-tok-01")
    sb_guard.authorize_action("pilot_calibration", "t", "s2", "CAIN42-MERT2-AUTH:pilot_calibration:valid-tok-02")
    check_true("ADV-23_valid_receipt_chain", "receipt_integrity", lambda: (lambda ok, n, m: (ok and n == 2, f"ok={ok}, n={n}"))(*MCPGateMERT2Guard.verify_receipt_chain(sb_guard.receipts_path)))

    def check_tampered_chain():
        tampered = sandbox / "tampered_receipts.jsonl"
        lines = sb_guard.receipts_path.read_text().splitlines()
        r0 = json.loads(lines[0])
        r0["scope"] = "forged"
        lines[0] = json.dumps(r0, sort_keys=True)
        tampered.write_text("\n".join(lines) + "\n", encoding="utf-8")
        ok, _, msg = MCPGateMERT2Guard.verify_receipt_chain(tampered)
        return (not ok), f"tamper_caught={not ok}, msg={msg}"
    check_true("ADV-24_tampered_receipt_caught", "receipt_integrity", check_tampered_chain)

    # Anti-leakage across all 4 domains for fresh confirmatory seeds 201..220 (25-28)
    for idx, dname in enumerate(("StrEditDSL", "Grid2DDSL", "LogicCircDSL", "ModArithDSL"), 25):
        def check_disjoint(dn=dname):
            dom = DOMAINS[dn]
            for sd in range(201, 221):
                learn, test = dom.generate_procedural(sd, 2)
                if {t.family for t in learn} & {t.family for t in test}:
                    return False, f"Family overlap on {dn} seed={sd}"
                if dn == "LogicCircDSL":
                    for t in test:
                        if {json.dumps(e, sort_keys=True) for e, _ in t.train} & {json.dumps(e, sort_keys=True) for e, _ in t.hidden}:
                            return False, f"Row overlap on {t.task_id}"
            return True, f"20 confirmatory seeds (201..220) strictly family-disjoint on {dn}"
        check_true(f"ADV-{idx}_zero_family_leak_{dname}", "anti_leakage", check_disjoint)

    shutil.rmtree(sandbox, ignore_errors=True)
    passed = sum(1 for r in results if r["passed"])
    summary = {
        "total_tests": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "all_passed": passed == len(results),
        "note": "Internal default-deny research runner adversarial suite; not an externally audited production MCPGate deployment.",
        "tests": results,
    }
    (ROOT / "adversarial" / "MERT2_ADVERSARIAL_RESULTS.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"MERT-2 ADVERSARIAL SUITE: {passed}/{len(results)} PASS")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    run_suite()
