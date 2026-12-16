#!/usr/bin/env python3
"""CAIN-42 MERT-2 — Frozen 20-Seed, 4-Domain Confirmatory Runner (Seeds 201..220).

Evaluates MERT-2 head-to-head against frozen V13_FROZEN_PREDECESSOR, equal-ledger
G0_EQ_LEDGER_G3, frozen human-engineered HAND_BASELINE, and RANDOM_CTRL across:
  1. StrEditDSL   (8 arms x 54 tasks x 20 seeds)
  2. Grid2DDSL    (8 arms x 44 tasks x 20 seeds) [BLIND TRANSFER A]
  3. LogicCircDSL (9 arms x 44 tasks x 20 seeds) [V13 H9/H10 TARGET]
  4. ModArithDSL  (8 arms x 44 tasks x 20 seeds) [BLIND TRANSFER C - NEW 4TH DOMAIN]
"""
from __future__ import annotations

import gc
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "governor"))

from domains import (
    GRID_2D_DOMAIN,
    LOGIC_CIRC_DOMAIN,
    MOD_ARITH_DOMAIN,
    STR_EDIT_DOMAIN,
    DomainSpec,
    Task,
)
from mcpgate_guard import MCPGateMERT2Guard
from mert2_engine import (
    AlgebraicKnowledge,
    MacroLibrary,
    MetaEvaluator,
    TaskResult,
    discover_algebraic_laws,
    evolve_g5_meta_schedule,
    evolve_meta_evaluator,
    hand_algebraic_knowledge,
    hand_macro_library,
    mine_improved_library,
    random_algebraic_knowledge,
    random_macro_library,
    random_meta_evaluator,
    synthesize_task,
)

SEEDS = list(range(201, 221))
OP_BUDGET = 3000
POOL_LIMIT = 10


def _eval_arm(
    dom: DomainSpec,
    arm: str,
    seed: int,
    tasks: list[Task],
    op_budget: int,
    alg: AlgebraicKnowledge | None,
    lib: MacroLibrary | None,
    evaluator: MetaEvaluator | None,
    use_oe: bool,
    use_unary_inv: bool,
    use_binary_inv: bool,
    disc_ops: int,
    disc_cpu_s: float,
    raw_fh,
) -> dict[str, Any]:
    results: list[TaskResult] = []
    for t in tasks:
        r = synthesize_task(
            dom, t, op_budget=op_budget, alg=alg, lib=lib, evaluator=evaluator,
            use_oe=use_oe, use_unary_inv=use_unary_inv, use_binary_inv=use_binary_inv,
        )
        results.append(r)
        rec = {
            "seed": seed,
            "domain": dom.name,
            "arm": arm,
            "task_id": r.task_id,
            "family": r.family,
            "source": r.source,
            "status": r.status,
            "train_ok": r.train_ok,
            "hidden_ok": r.hidden_ok,
            "program": r.program_str,
            "expanded_ast": r.expanded_ast_str,
            "search_ops": r.search_ops,
            "search_cpu_s": round(r.search_cpu_s, 6),
            "pool_size": r.pool_size,
            "used_unary_inv": r.used_unary_inv,
            "used_binary_inv": r.used_binary_inv,
            "used_macro": r.used_macro,
        }
        raw_fh.write(json.dumps(rec, separators=(",", ":")) + "\n")

    n = len(results)
    solved = sum(1 for r in results if r.status == 1)
    wrong = sum(1 for r in results if r.status == -1)
    unans = sum(1 for r in results if r.status == 0)
    proc_res = [r for r in results if r.source == "procedural"]
    ha_res = [r for r in results if r.source == "hand_authored"]
    search_ops = sum(r.search_ops for r in results)
    search_cpu_s = sum(r.search_cpu_s for r in results)

    return {
        "seed": seed,
        "domain": dom.name,
        "arm": arm,
        "n_tasks": n,
        "solved": solved,
        "wrong": wrong,
        "unanswered": unans,
        "solve_rate": solved / n if n else 0.0,
        "wrong_rate": wrong / n if n else 0.0,
        "proc_solved": sum(1 for r in proc_res if r.status == 1),
        "proc_total": len(proc_res),
        "ha_solved": sum(1 for r in ha_res if r.status == 1),
        "ha_total": len(ha_res),
        "used_binary_inv_count": sum(1 for r in results if r.used_binary_inv),
        "search_ops": search_ops,
        "discovery_ops": disc_ops,
        "total_ops": search_ops + disc_ops,
        "search_cpu_s": round(search_cpu_s, 6),
        "discovery_cpu_s": round(disc_cpu_s, 6),
        "total_cpu_s": round(search_cpu_s + disc_cpu_s, 6),
        "op_budget_per_task": op_budget,
    }


def run_domain(
    dom: DomainSpec,
    seed: int,
    frozen_ev_from_str: MetaEvaluator | None,
    raw_fh,
    include_adapt_ev: bool = False,
) -> tuple[list[dict[str, Any]], MetaEvaluator, dict[str, Any]]:
    learn, test_proc = dom.generate_procedural(seed=seed, n_per_fam=2)
    test = test_proc + dom.hand_authored_tasks()
    n_test = len(test)
    sums: list[dict[str, Any]] = []

    # 1. G0_PLAIN
    sums.append(_eval_arm(dom, "G0_PLAIN", seed, test, OP_BUDGET, None, None, None, False, False, False, 0, 0.0, raw_fh))

    # 2. V13_FROZEN_PREDECESSOR (exact V13 G3 stack: unary laws + unary inverses + learned op order + Pareto macros; NO binary inv)
    alg_v13 = discover_algebraic_laws(dom, discover_binary_inverses=False)
    lib_v13, _ = mine_improved_library(dom, learn, OP_BUDGET, alg_v13, use_binary_inv=False)
    sums.append(_eval_arm(
        dom, "V13_FROZEN_PREDECESSOR", seed, test, OP_BUDGET, alg_v13, lib_v13, None,
        True, True, False, alg_v13.discovery_ops + lib_v13.discovery_ops, alg_v13.discovery_cpu_s + lib_v13.discovery_cpu_s, raw_fh,
    ))

    # 3. MERT2_G3_BINV (unary + binary cancellative inverses + bidirectional meet-in-the-middle + learned op order + Pareto macros)
    alg = discover_algebraic_laws(dom, discover_binary_inverses=True)
    lib3, r1_res = mine_improved_library(dom, learn, OP_BUDGET, alg, use_binary_inv=True)
    g3_dops = alg.discovery_ops + lib3.discovery_ops
    g3_dcpu = alg.discovery_cpu_s + lib3.discovery_cpu_s
    s_g3 = _eval_arm(dom, "MERT2_G3_BINV", seed, test, OP_BUDGET, alg, lib3, None, True, True, True, g3_dops, g3_dcpu, raw_fh)
    sums.append(s_g3)

    # 4. G0_EQ_LEDGER_G3 (equal full-ledger ops per task to MERT2_G3_BINV!)
    eq_b = max(OP_BUDGET, int(round(s_g3["total_ops"] / max(1, n_test))))
    sums.append(_eval_arm(dom, "G0_EQ_LEDGER_G3", seed, test, eq_b, None, None, None, False, False, False, 0, 0.0, raw_fh))

    # 5. Meta-Evaluator arm(s)
    if frozen_ev_from_str is None:
        # Source domain (StrEditDSL): evolve Meta-Evaluator w* strictly on StrEditDSL learn split
        ev_local = evolve_meta_evaluator(dom, learn, OP_BUDGET, alg, lib3, pool_limit=POOL_LIMIT, seed=seed, use_binary_inv=True)
        g4_dops = g3_dops + ev_local.calibration_ops
        g4_dcpu = g3_dcpu + ev_local.calibration_cpu_s
        sums.append(_eval_arm(dom, "MERT2_G4_METAEVAL", seed, test, OP_BUDGET, alg, lib3, ev_local, True, True, True, g4_dops, g4_dcpu, raw_fh))
        ev_for_g5 = ev_local
        ev_dops, ev_dcpu = ev_local.calibration_ops, ev_local.calibration_cpu_s
    else:
        # Transfer domain: evaluate frozen w* from StrEditDSL (G6_FROZEN_EV)
        ev_frozen = MetaEvaluator(
            mode="evolved", weights=list(frozen_ev_from_str.weights),
            pool_limit=POOL_LIMIT, adaptive_pool=True,
            provenance={"transferred_zero_shot_from": "StrEditDSL", "weights": list(frozen_ev_from_str.weights)},
        )
        sums.append(_eval_arm(dom, "G6_FROZEN_EV", seed, test, OP_BUDGET, alg, lib3, ev_frozen, True, True, True, g3_dops, g3_dcpu, raw_fh))
        ev_for_g5 = ev_frozen
        ev_dops, ev_dcpu = 0, 0.0
        ev_local = ev_frozen

        if include_adapt_ev:
            # Also evaluate zero-shot transferred Meta-Evaluator evolution algorithm on new domain's learn split!
            ev_adapt = evolve_meta_evaluator(dom, learn, OP_BUDGET, alg, lib3, pool_limit=POOL_LIMIT, seed=seed, use_binary_inv=True)
            sums.append(_eval_arm(
                dom, "G6_ADAPT_EV", seed, test, OP_BUDGET, alg, lib3, ev_adapt,
                True, True, True, g3_dops + ev_adapt.calibration_ops, g3_dcpu + ev_adapt.calibration_cpu_s, raw_fh,
            ))
            ev_for_g5 = ev_adapt
            ev_dops, ev_dcpu = ev_adapt.calibration_ops, ev_adapt.calibration_cpu_s
            ev_local = ev_adapt

    # 6. MERT2_G5_METASCHED (Progressive Two-Tier Meta-Search Scheduler)
    lib5 = evolve_g5_meta_schedule(dom, learn, OP_BUDGET, alg, lib3, r1_res, ev_for_g5, use_binary_inv=True)
    g5_dops = alg.discovery_ops + lib5.discovery_ops + ev_dops
    g5_dcpu = alg.discovery_cpu_s + lib5.discovery_cpu_s + ev_dcpu
    sums.append(_eval_arm(dom, "MERT2_G5_METASCHED", seed, test, OP_BUDGET, alg, lib5, ev_for_g5, True, True, True, g5_dops, g5_dcpu, raw_fh))

    # 7. HAND_BASELINE
    h_alg = hand_algebraic_knowledge(dom)
    h_lib = hand_macro_library(dom)
    h_ev = MetaEvaluator(mode="hand_mdl", pool_limit=POOL_LIMIT, adaptive_pool=True)
    sums.append(_eval_arm(dom, "HAND_BASELINE", seed, test, OP_BUDGET, h_alg, h_lib, h_ev, True, True, False, 0, 0.0, raw_fh))

    # 8. RANDOM_CTRL
    r_alg = random_algebraic_knowledge(dom, alg, seed=seed)
    r_lib = random_macro_library(dom, lib3, seed=seed)
    r_ev = random_meta_evaluator(seed=seed, pool_limit=POOL_LIMIT)
    sums.append(_eval_arm(dom, "RANDOM_CTRL", seed, test, OP_BUDGET, r_alg, r_lib, r_ev, True, False, False, 0, 0.0, raw_fh))

    prov = {
        "seed": seed,
        "domain": dom.name,
        "alg_pruned_unary": len(alg.pruned_unary_pairs),
        "alg_unary_inverses": alg.exact_inverses,
        "alg_binary_inverses": alg.binary_inverses,
        "alg_comm": sorted(alg.commutative_ops),
        "alg_idemp_bin": sorted(alg.idempotent_binary_ops),
        "alg_annih_bin": sorted(alg.annihilating_binary_ops),
        "g3_macros_u": [str(v) for v in lib3.unary_macros.values()],
        "g3_macros_b": [str(v) for v in lib3.binary_macros.values()],
        "evaluator_provenance": ev_local.provenance,
        "g5_schedule": lib5.schedule.provenance if lib5.schedule else None,
    }
    return sums, ev_local, prov


def main() -> None:
    guard = MCPGateMERT2Guard(ROOT)
    receipt = guard.authorize_action(
        action="confirmatory_run",
        actor="CAIN42-MERT2-Confirmatory",
        scope="20_seeds_4_domains_G0_to_G6",
        auth_token="CAIN42-MERT2-AUTH:confirmatory_run:frozen-20261216-mert2",
        requested_workers=1,
    )
    print(f"MCPGate authorized MERT-2 confirmatory_run: receipt={receipt['receipt_sha256'][:16]}...", flush=True)

    raw_dir = ROOT / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / "mert2_raw_evaluations.jsonl"
    sum_path = raw_dir / "mert2_seed_summaries.jsonl"
    prov_path = raw_dir / "mert2_discovery_provenance.jsonl"
    env_path = raw_dir / "mert2_environment.json"

    t_w0 = time.monotonic()
    t_c0 = time.process_time()
    total_evals = 0

    with raw_path.open("w", encoding="utf-8") as raw_fh, \
         sum_path.open("w", encoding="utf-8") as sum_fh, \
         prov_path.open("w", encoding="utf-8") as prov_fh:

        for idx, seed in enumerate(SEEDS, 1):
            guard.check_resources(requested_workers=1)
            st0 = time.monotonic()

            s_str, ev_str, p_str = run_domain(STR_EDIT_DOMAIN, seed, None, raw_fh, include_adapt_ev=False)
            s_grd, _, p_grd = run_domain(GRID_2D_DOMAIN, seed, ev_str, raw_fh, include_adapt_ev=False)
            s_lgc, _, p_lgc = run_domain(LOGIC_CIRC_DOMAIN, seed, ev_str, raw_fh, include_adapt_ev=True)
            s_mod, _, p_mod = run_domain(MOD_ARITH_DOMAIN, seed, ev_str, raw_fh, include_adapt_ev=False)

            all_s = s_str + s_grd + s_lgc + s_mod
            for s in all_s:
                sum_fh.write(json.dumps(s, sort_keys=True) + "\n")
                total_evals += s["n_tasks"]
            for p in (p_str, p_grd, p_lgc, p_mod):
                prov_fh.write(json.dumps(p, sort_keys=True) + "\n")

            raw_fh.flush()
            sum_fh.flush()
            prov_fh.flush()

            def _rate(lst, arm):
                return next(x["solve_rate"] for x in lst if x["arm"] == arm)

            guard.write_checkpoint(f"seed_{seed}", {
                "seed": seed,
                "str_g3": _rate(s_str, "MERT2_G3_BINV"),
                "grid_g3": _rate(s_grd, "MERT2_G3_BINV"),
                "logic_g3": _rate(s_lgc, "MERT2_G3_BINV"),
                "logic_v13": _rate(s_lgc, "V13_FROZEN_PREDECESSOR"),
                "mod_g3": _rate(s_mod, "MERT2_G3_BINV"),
                "mod_v13": _rate(s_mod, "V13_FROZEN_PREDECESSOR"),
            })
            gc.collect()
            dt = time.monotonic() - st0
            print(
                f"[{idx:2d}/{len(SEEDS)}] seed={seed} ({dt:4.1f}s) | "
                f"Str={100*_rate(s_str,'MERT2_G3_BINV'):4.1f}% | "
                f"Grid={100*_rate(s_grd,'MERT2_G3_BINV'):4.1f}% | "
                f"Logic={100*_rate(s_lgc,'MERT2_G3_BINV'):4.1f}% (V13={100*_rate(s_lgc,'V13_FROZEN_PREDECESSOR'):4.1f}%) | "
                f"Mod={100*_rate(s_mod,'MERT2_G3_BINV'):4.1f}% (V13={100*_rate(s_mod,'V13_FROZEN_PREDECESSOR'):4.1f}%)",
                flush=True,
            )

    wall_s = time.monotonic() - t_w0
    cpu_s = time.process_time() - t_c0
    snap = guard.resource_snapshot()
    env_meta = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python_version": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "seeds": SEEDS,
        "op_budget": OP_BUDGET,
        "pool_limit": POOL_LIMIT,
        "total_evaluations": total_evals,
        "wall_seconds": round(wall_s, 3),
        "cpu_seconds": round(cpu_s, 3),
        "resource_snapshot": snap,
        "authorization_receipt": receipt["receipt_sha256"],
    }
    env_path.write_text(json.dumps(env_meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nMERT-2 CONFIRMATORY COMPLETE: {total_evals} evals in {wall_s:.1f}s wall ({cpu_s:.1f}s CPU), peak_rss={snap['peak_rss_mb']}MB")


if __name__ == "__main__":
    main()
