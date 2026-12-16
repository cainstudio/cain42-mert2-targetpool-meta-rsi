#!/usr/bin/env python3
"""CAIN-42 MERT-2 — Exact Statistical Audit & 10-Hypothesis Evaluation."""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "governor"))

from exact_stats import holm_bonferroni, summarize_paired_contrast
from mcpgate_guard import MCPGateMERT2Guard


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    guard = MCPGateMERT2Guard(ROOT)
    guard.authorize_action(
        action="statistical_audit",
        actor="CAIN42-MERT2-Auditor",
        scope="exact_stats_10_preregistered_hypotheses_4_domains",
        auth_token="CAIN42-MERT2-AUTH:statistical_audit:audit-mert2-001",
    )

    sums = load_jsonl(ROOT / "raw" / "mert2_seed_summaries.jsonl")
    raw_rows = load_jsonl(ROOT / "raw" / "mert2_raw_evaluations.jsonl")

    by_da: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for row in sums:
        by_da[(row["domain"], row["arm"])].append(row)
    for k in by_da:
        by_da[k].sort(key=lambda r: r["seed"])

    task_status = {(r["domain"], r["arm"], r["seed"], r["task_id"]): r["status"] for r in raw_rows}

    def arm_table(dom: str) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for arm in sorted({a for (d, a) in by_da if d == dom}):
            rows = by_da[(dom, arm)]
            n_tot = sum(r["n_tasks"] for r in rows)
            s_tot = sum(r["solved"] for r in rows)
            w_tot = sum(r["wrong"] for r in rows)
            p_s = sum(r["proc_solved"] for r in rows)
            p_n = sum(r["proc_total"] for r in rows)
            h_s = sum(r["ha_solved"] for r in rows)
            h_n = sum(r["ha_total"] for r in rows)
            out[arm] = {
                "n_seeds": len(rows),
                "n_evals": n_tot,
                "solved": s_tot,
                "wrong": w_tot,
                "solve_rate": s_tot / n_tot if n_tot else 0.0,
                "wrong_rate": w_tot / n_tot if n_tot else 0.0,
                "proc_solve_rate": p_s / p_n if p_n else 0.0,
                "ha_solve_rate": h_s / h_n if h_n else 0.0,
                "used_binary_inv_count": sum(r.get("used_binary_inv_count", 0) for r in rows),
                "search_ops": sum(r["search_ops"] for r in rows),
                "discovery_ops": sum(r["discovery_ops"] for r in rows),
                "total_ops": sum(r["total_ops"] for r in rows),
                "search_cpu_s": round(sum(r["search_cpu_s"] for r in rows), 4),
                "discovery_cpu_s": round(sum(r["discovery_cpu_s"] for r in rows), 4),
                "total_cpu_s": round(sum(r["total_cpu_s"] for r in rows), 4),
            }
        return out

    def paired_contrast(dom: str, arm_a: str, arm_b: str, name: str, metric: str = "solve_rate") -> dict[str, Any]:
        ra = by_da[(dom, arm_a)]
        rb = by_da[(dom, arm_b)]
        assert [r["seed"] for r in ra] == [r["seed"] for r in rb]
        va = [r[metric] for r in ra]
        vb = [r[metric] for r in rb]
        tw, tl = 0, 0
        if metric == "solve_rate":
            keys_a = [(r["seed"], r["task_id"]) for r in raw_rows if r["domain"] == dom and r["arm"] == arm_a]
            for sd, tid in keys_a:
                sa = 1 if task_status[(dom, arm_a, sd, tid)] == 1 else 0
                sb = 1 if task_status[(dom, arm_b, sd, tid)] == 1 else 0
                if sa > sb:
                    tw += 1
                elif sb > sa:
                    tl += 1
        res = summarize_paired_contrast(name, va, vb, task_wins=tw if metric == "solve_rate" else None, task_losses=tl if metric == "solve_rate" else None)
        ops_a = sum(r["total_ops"] for r in ra)
        ops_b = sum(r["total_ops"] for r in rb)
        cpu_a = sum(r["total_cpu_s"] for r in ra)
        cpu_b = sum(r["total_cpu_s"] for r in rb)
        res["domain"] = dom
        res["arm_a"] = arm_a
        res["arm_b"] = arm_b
        res["full_ledger_ops_ratio_a_over_b"] = round(ops_a / max(1, ops_b), 4)
        res["full_ledger_cpu_ratio_a_over_b"] = round(cpu_a / max(1e-9, cpu_b), 4)
        return res

    # (h_id, domain, arm_a, arm_b, min_bar, max_ops_ratio, max_cpu_ratio)
    primary_specs = [
        ("H1_STR_G3_VS_G0_EQ", "StrEditDSL", "MERT2_G3_BINV", "G0_EQ_LEDGER_G3", 0.05, 1.00, 1.05),
        ("H2_STR_G3_VS_HAND", "StrEditDSL", "MERT2_G3_BINV", "HAND_BASELINE", 0.02, None, None),
        ("H3_LOGIC_MERT2_VS_V13", "LogicCircDSL", "MERT2_G3_BINV", "V13_FROZEN_PREDECESSOR", 0.05, 1.00, 1.00),
        ("H4_LOGIC_MERT2_VS_HAND", "LogicCircDSL", "MERT2_G3_BINV", "HAND_BASELINE", 0.05, 1.00, None),
        ("H5_LOGIC_META_EVAL_VS_G3", "LogicCircDSL", "G6_ADAPT_EV", "MERT2_G3_BINV", 0.0, None, None),
        ("H6_LOGIC_G5_VS_G4", "LogicCircDSL", "MERT2_G5_METASCHED", "G6_ADAPT_EV", 0.0, None, None),
        ("H7_GRID_MERT2_VS_G0_EQ", "Grid2DDSL", "MERT2_G3_BINV", "G0_EQ_LEDGER_G3", 0.05, None, None),
        ("H8_GRID_MERT2_VS_V13", "Grid2DDSL", "MERT2_G3_BINV", "V13_FROZEN_PREDECESSOR", 0.0, None, None),
        ("H9_MOD_MERT2_VS_V13", "ModArithDSL", "MERT2_G3_BINV", "V13_FROZEN_PREDECESSOR", 0.05, None, None),
        ("H10_MOD_MERT2_VS_HAND", "ModArithDSL", "MERT2_G3_BINV", "HAND_BASELINE", 0.05, None, None),
    ]

    primaries: list[dict[str, Any]] = []
    for h_id, dom, a, b, min_bar, max_ops_r, max_cpu_r in primary_specs:
        c = paired_contrast(dom, a, b, h_id, "solve_rate")
        c["min_bar"] = min_bar
        c["max_ops_ratio"] = max_ops_r
        c["max_cpu_ratio"] = max_cpu_r
        if h_id == "H5_LOGIC_META_EVAL_VS_G3":
            wc = paired_contrast(dom, a, b, h_id + "_WRONG", "wrong_rate")
            c["wrong_rate_diff"] = wc["diff"]
            c["wrong_rate_ci_95"] = wc["ci_95"]
            c["wrong_rate_p_seed_two_sided"] = wc["p_seed_two_sided"]
        primaries.append(c)

    holm_ps = holm_bonferroni([p["p_seed_two_sided"] for p in primaries])
    for p, hp in zip(primaries, holm_ps):
        p["p_holm"] = hp
        meets_bar = (p["diff"] > 0.0) if p["min_bar"] == 0.0 else (p["diff"] >= p["min_bar"])
        meets_ops = True if p["max_ops_ratio"] is None else (p["full_ledger_ops_ratio_a_over_b"] <= p["max_ops_ratio"])
        meets_cpu = True if p["max_cpu_ratio"] is None else (p["full_ledger_cpu_ratio_a_over_b"] <= p["max_cpu_ratio"])
        meets_w = True if "wrong_rate_diff" not in p else (p["wrong_rate_diff"] < 0.0)
        if meets_bar and meets_ops and meets_cpu and meets_w and hp < 0.05:
            p["verdict"] = "SUPPORTED"
        elif p["diff"] < 0.0 and hp < 0.05:
            p["verdict"] = "REGRESSION"
        else:
            p["verdict"] = "NOT_SUPPORTED"

    secondaries = [
        paired_contrast("LogicCircDSL", "MERT2_G3_BINV", "G0_EQ_LEDGER_G3", "SEC_LOGIC_G3_VS_G0_EQ"),
        paired_contrast("LogicCircDSL", "G6_FROZEN_EV", "MERT2_G3_BINV", "SEC_LOGIC_FROZEN_EV_VS_G3"),
        paired_contrast("LogicCircDSL", "MERT2_G3_BINV", "RANDOM_CTRL", "SEC_LOGIC_G3_VS_RANDOM"),
        paired_contrast("ModArithDSL", "MERT2_G3_BINV", "G0_EQ_LEDGER_G3", "SEC_MOD_G3_VS_G0_EQ"),
        paired_contrast("ModArithDSL", "MERT2_G3_BINV", "RANDOM_CTRL", "SEC_MOD_G3_VS_RANDOM"),
        paired_contrast("ModArithDSL", "MERT2_G5_METASCHED", "G6_FROZEN_EV", "SEC_MOD_G5_VS_FROZEN_EV"),
        paired_contrast("Grid2DDSL", "MERT2_G3_BINV", "HAND_BASELINE", "SEC_GRID_G3_VS_HAND"),
        paired_contrast("Grid2DDSL", "MERT2_G3_BINV", "RANDOM_CTRL", "SEC_GRID_G3_VS_RANDOM"),
        paired_contrast("StrEditDSL", "MERT2_G5_METASCHED", "MERT2_G4_METAEVAL", "SEC_STR_G5_VS_G4"),
    ]

    report = {
        "scientific_status": {
            "AGI": "NOT ESTABLISHED",
            "RSI": "EXPERIMENTAL",
            "LEVEL_E": "NOT ESTABLISHED",
            "independent_external_replications": 0,
        },
        "domain_tables": {d: arm_table(d) for d in ("StrEditDSL", "Grid2DDSL", "LogicCircDSL", "ModArithDSL")},
        "primary_hypotheses": primaries,
        "primary_supported_count": sum(1 for p in primaries if p["verdict"] == "SUPPORTED"),
        "primary_total_count": len(primaries),
        "secondary_diagnostics": secondaries,
    }
    (ROOT / "experiments" / "MERT2_STATISTICAL_AUDIT.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print("=== MERT-2 STATISTICAL AUDIT SUMMARY ===")
    for dom in ("StrEditDSL", "Grid2DDSL", "LogicCircDSL", "ModArithDSL"):
        print(f"\n--- {dom} ---")
        for arm, st in report["domain_tables"][dom].items():
            print(
                f"  {arm:22s} solved={100*st['solve_rate']:5.1f}% (proc={100*st['proc_solve_rate']:5.1f}% ha={100*st['ha_solve_rate']:5.1f}%) "
                f"wrong={100*st['wrong_rate']:4.1f}% binv={st['used_binary_inv_count']:4d} | tot_ops={st['total_ops']:9d} cpu={st['total_cpu_s']:5.2f}s"
            )
    print(f"\n--- 10 PREREGISTERED PRIMARY HYPOTHESES ({report['primary_supported_count']}/{report['primary_total_count']} SUPPORTED) ---")
    for p in primaries:
        ex = f" wrong_diff={100*p['wrong_rate_diff']:+.2f}pp" if "wrong_rate_diff" in p else ""
        print(
            f"  {p['contrast']:28s} diff={100*p['diff']:+6.2f}pp CI=[{100*p['ci_95'][0]:+5.2f},{100*p['ci_95'][1]:+5.2f}] "
            f"seeds={p['seed_wins']}+/{p['seed_losses']}-/{p['seed_ties']}= p_holm={p['p_holm']:.5f} "
            f"ops_r={p['full_ledger_ops_ratio_a_over_b']:.3f} cpu_r={p['full_ledger_cpu_ratio_a_over_b']:.3f}{ex} -> {p['verdict']}"
        )


if __name__ == "__main__":
    main()
