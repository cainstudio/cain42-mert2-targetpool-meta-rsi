#!/usr/bin/env python3
"""CAIN-42 MERT-2 — Independent Clean-Room Offline Verifier (4 Domains, 10 Primary Hypotheses)."""
from __future__ import annotations

import collections
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def exact_binom_two_sided(k: int, n: int) -> float:
    if n <= 0:
        return 1.0
    m = min(k, n - k)
    tail = sum(math.comb(n, i) for i in range(0, m + 1))
    return min(1.0, (2 * tail) / (1 << n))


def holm(ps: list[float]) -> list[float]:
    m = len(ps)
    idx = sorted(enumerate(ps), key=lambda x: x[1])
    adj = [0.0] * m
    run_max = 0.0
    for r, (oi, p) in enumerate(idx):
        val = min(1.0, p * (m - r))
        if val > run_max:
            run_max = val
        adj[oi] = run_max
    return adj


def verify_sha256_file(root: Path, sha_file: Path) -> tuple[bool, str]:
    if not sha_file.exists():
        return False, f"Missing {sha_file.name}"
    checked = 0
    for line in sha_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected, rel = line.split(None, 1)
        rel = rel.lstrip("*").strip()
        target = root / rel
        if not target.exists():
            return False, f"Missing hashed file: {rel}"
        actual = sha256_file(target)
        if actual != expected:
            return False, f"SHA-256 mismatch on {rel}: expected {expected[:12]} got {actual[:12]}"
        checked += 1
    return True, f"{checked} files verified"


def verify_all(root: Path) -> tuple[bool, list[dict[str, Any]]]:
    checks: list[dict[str, Any]] = []
    sys.path.insert(0, str(root / "engine"))
    sys.path.insert(0, str(root / "governor"))

    from domains import DOMAINS
    from mcpgate_guard import MCPGateMERT2Guard
    from mert2_engine import parse_ast_str

    def record(name: str, ok: bool, detail: str):
        checks.append({"check": name, "passed": bool(ok), "detail": detail})

    # 1. FROZEN.sha256
    ok, msg = verify_sha256_file(root, root / "FROZEN.sha256")
    record("1_frozen_sha256", ok, msg)

    # 2. MANIFEST.sha256
    man = root / "MANIFEST.sha256"
    if man.exists():
        ok, msg = verify_sha256_file(root, man)
        record("2_manifest_sha256", ok, msg)
    else:
        record("2_manifest_sha256", True, "Pre-package workspace check")

    # 3. Receipt chain
    ok, cnt, msg = MCPGateMERT2Guard.verify_receipt_chain(root / "governor" / "receipts.jsonl")
    record("3_receipt_chain", ok and cnt >= 2, f"count={cnt}, status={msg}")

    # 4. Mandatory scientific status
    audit_path = root / "experiments" / "MERT2_STATISTICAL_AUDIT.json"
    if not audit_path.exists():
        record("4_audit_file", False, "MERT2_STATISTICAL_AUDIT.json missing")
        return False, checks
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    st = audit.get("scientific_status", {})
    status_ok = (
        st.get("AGI") == "NOT ESTABLISHED"
        and st.get("RSI") == "EXPERIMENTAL"
        and st.get("LEVEL_E") == "NOT ESTABLISHED"
        and st.get("independent_external_replications") == 0
    )
    record("4_mandatory_status_labels", status_ok, json.dumps(st, sort_keys=True))

    # 5. Raw-to-summary parity
    raw_rows = [json.loads(l) for l in (root / "raw" / "mert2_raw_evaluations.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    sum_rows = [json.loads(l) for l in (root / "raw" / "mert2_seed_summaries.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    grp: dict[tuple[int, str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for r in raw_rows:
        grp[(r["seed"], r["domain"], r["arm"])].append(r)

    mismatches = 0
    for s in sum_rows:
        rs = grp[(s["seed"], s["domain"], s["arm"])]
        if len(rs) != s["n_tasks"] or sum(1 for x in rs if x["status"] == 1) != s["solved"] or sum(1 for x in rs if x["status"] == -1) != s["wrong"] or sum(x["search_ops"] for x in rs) != s["search_ops"]:
            mismatches += 1
    expected_rows = sum(s["n_tasks"] for s in sum_rows)
    record("5_raw_to_summary_parity", mismatches == 0 and len(raw_rows) == expected_rows and len(raw_rows) >= 30000,
           f"raw_rows={len(raw_rows)}, seed_summaries={len(sum_rows)}, mismatches={mismatches}")

    # 6. Independent AST re-evaluation on hidden examples across ALL 4 domains (seeds 201 & 220)
    recheck_seeds = {201, 220}
    task_lookup: dict[tuple[int, str, str], Any] = {}
    for sd in recheck_seeds:
        for dname, dom in DOMAINS.items():
            _, test_p = dom.generate_procedural(sd, 2)
            for t in test_p + dom.hand_authored_tasks():
                task_lookup[(sd, dname, t.task_id)] = t

    ast_checked = 0
    ast_mismatches = 0
    for r in raw_rows:
        if r["seed"] not in recheck_seeds:
            continue
        t = task_lookup.get((r["seed"], r["domain"], r["task_id"]))
        if t is None:
            ast_mismatches += 1
            continue
        dom = DOMAINS[r["domain"]]
        if r["expanded_ast"] is None:
            if r["status"] != 0:
                ast_mismatches += 1
        else:
            ast = parse_ast_str(r["expanded_ast"])
            tr_ok = dom.eval_batch(ast, [e for e, _ in t.train], None)[0] == tuple(y for _, y in t.train)
            hd_ok = dom.eval_batch(ast, [e for e, _ in t.hidden], None)[0] == tuple(y for _, y in t.hidden)
            exp_status = 1 if (tr_ok and hd_ok) else -1
            if tr_ok != r["train_ok"] or hd_ok != r["hidden_ok"] or exp_status != r["status"]:
                ast_mismatches += 1
        ast_checked += 1
    record("6_independent_ast_reevaluation", ast_mismatches == 0 and ast_checked > 0,
           f"checked={ast_checked} programs across 4 domains (seeds 201 & 220), mismatches={ast_mismatches}")

    # 7. Exact integer math.comb + Holm recomputation of all 10 primary hypotheses
    by_da: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for s in sum_rows:
        by_da[(s["domain"], s["arm"])].append(s)
    for k in by_da:
        by_da[k].sort(key=lambda r: r["seed"])

    recomp_ps = []
    stat_mismatches = 0
    primaries = audit["primary_hypotheses"]
    for p in primaries:
        ra = by_da[(p["domain"], p["arm_a"])]
        rb = by_da[(p["domain"], p["arm_b"])]
        diffs = [a["solve_rate"] - b["solve_rate"] for a, b in zip(ra, rb)]
        wins = sum(1 for d in diffs if d > 1e-12)
        losses = sum(1 for d in diffs if d < -1e-12)
        p_exact = exact_binom_two_sided(wins, wins + losses)
        mean_d = sum(diffs) / len(diffs)
        recomp_ps.append(p_exact)
        if wins != p["seed_wins"] or losses != p["seed_losses"] or abs(mean_d - p["diff"]) > 1e-9 or abs(p_exact - p["p_seed_two_sided"]) > 1e-12:
            stat_mismatches += 1
    for p, hp in zip(primaries, holm(recomp_ps)):
        if abs(hp - p["p_holm"]) > 1e-12:
            stat_mismatches += 1
    record("7_exact_statistics_recomputation", stat_mismatches == 0 and len(primaries) == 10,
           f"10/10 primary hypotheses exact math.comb + Holm recomputed, mismatches={stat_mismatches}")

    # 8. Adversarial suite
    adv_path = root / "adversarial" / "MERT2_ADVERSARIAL_RESULTS.json"
    if adv_path.exists():
        adv = json.loads(adv_path.read_text(encoding="utf-8"))
        record("8_adversarial_suite", bool(adv.get("all_passed")) and adv.get("passed", 0) >= 28,
               f"{adv.get('passed')}/{adv.get('total_tests')} PASS")
    else:
        record("8_adversarial_suite", False, "MERT2_ADVERSARIAL_RESULTS.json missing")

    return all(c["passed"] for c in checks), checks


def main() -> None:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    ok, checks = verify_all(root)
    for c in checks:
        print(f"[{'PASS' if c['passed'] else 'FAIL'}] {c['check']:34s} :: {c['detail']}")
    print(f"\nOVERALL OFFLINE VERIFICATION: {'PASS' if ok else 'FAIL'} ({sum(c['passed'] for c in checks)}/{len(checks)})")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
