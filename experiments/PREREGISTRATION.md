# CAIN-42 MERT-2 — Preregistered Confirmatory Protocol

**Mandatory Scientific Status:**  
`AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`

**Study ID:** `CAIN42-MERT2-TARGETPOOL-META-RSI` (advancing directly from frozen V13 commit `eee366c`)  
**Pre-Run Freeze Scope:** This document, `governor/mcpgate_guard.py`, `engine/exact_stats.py`, `engine/domains.py`, `engine/mert2_engine.py`, `experiments/run_mert2_confirmatory.py`, and `experiments/analyze_mert2.py` are hashed into `FROZEN.sha256` with UTC timestamp **prior to** running fresh confirmatory seeds `201..220` or touching blind transfer domains `Grid2DDSL` and `ModArithDSL`.

## 1. Bottlenecks Directly Targeted From Frozen V13 (`eee366c`)
1. **V13 H9 (`LogicCircDSL` depth-2 wall, `6.0%` vs `HAND_BASELINE` `8.3%`):** Replaced unary-only inverses with domain-agnostic **Autonomous Binary Cancellative Inverse Discovery + O(1) Bidirectional Binary Meet-in-the-Middle** (autonomously discovering `XOR↔XOR`, `xor_nz↔xor_nz`, `add↔sub`, `sub↔sub` from strided unlabeled probes).
2. **V13 H10 (Meta-Evaluator transfer `+0.00pp` null):** Implemented **Target-Pool Diversity Harvesting** (never OE-collapsing target hits, reserving half of pool slots for forward hits, 2-representative shallow OE under low-cardinality outputs) and multi-level internal calibration, testing BOTH frozen `w*` transfer (`G6_FROZEN_EV`) and transferred evaluator-evolution (`G6_ADAPT_EV`).
3. **V13 H6 (Round-2 compounding plateau, `−0.37pp`):** Replaced redundant Round-2 macro re-mining with **G5 Progressive Two-Tier Meta-Search Scheduler** (`evolve_g5_meta_schedule`: grammar contraction into High-Yield Core Tier with CV-optimized budget split `alpha*` and fail-closed full-grammar fallback).
4. **V13 H1 (`1.080×` CPU ratio miss):** Streamlined discovery & adaptive pooling to test strict full-ledger ops AND CPU parity.
5. **Expanded Blind Cross-Domain Transfer:** Added a **brand-new 4th structurally distinct domain (`ModArithDSL`: Symbolic Integer & Modular Arithmetic)** alongside `StrEditDSL`, `Grid2DDSL`, and `LogicCircDSL`, and included frozen **`V13_FROZEN_PREDECESSOR`** directly as a head-to-head arm across all 4 domains.

## 2. Frozen Design Parameters
- **Confirmatory Seeds:** `201, 202, ..., 220` (20 brand-new seeds; zero overlap with V13 seeds `101..120`; dev diagnostics used seed `1` on `StrEditDSL` and `LogicCircDSL` only; `Grid2DDSL` and `ModArithDSL` were strictly untouched prior to freeze).
- **Per-Task Op Budget:** `3,000` primitive ops (`max_cost = 5`, `pool_limit = 10`).
- **Total Confirmatory Evaluations:** `~30,640` across 4 domains × 20 fresh seeds (`StrEditDSL`: 8 arms × 54 tasks; `Grid2DDSL`: 8 arms × 44 tasks; `LogicCircDSL`: 9 arms × 44 tasks; `ModArithDSL`: 8 arms × 44 tasks).
- **Statistical Engine:** Exact integer combinatorics (`math.comb`) two-sided paired binomial sign test across seeds, deterministic paired bootstrap 95% CI (4,000 resamples, seed `20261216`), and Holm-Bonferroni correction across all 10 preregistered primary hypotheses (`alpha = 0.05`).

## 3. 10 Preregistered Primary Hypotheses (Holm-Bonferroni Family)
1. **`H1_STR_G3_VS_G0_EQ`**: On `StrEditDSL`, `MERT2_G3_BINV` beats `G0_EQ_LEDGER_G3` by `>= +0.05` (`p_holm < 0.05`) at full-ledger ops ratio `<= 1.00` AND full-ledger CPU ratio `<= 1.05`.
2. **`H2_STR_G3_VS_HAND`**: On `StrEditDSL`, `MERT2_G3_BINV` beats frozen `HAND_BASELINE` by `>= +0.02` (`p_holm < 0.05`).
3. **`H3_LOGIC_MERT2_VS_V13`**: On `LogicCircDSL`, `MERT2_G3_BINV` beats frozen `V13_FROZEN_PREDECESSOR` by `>= +0.05` (`p_holm < 0.05`) at full-ledger ops ratio `<= 1.00` AND CPU ratio `<= 1.00`.
4. **`H4_LOGIC_MERT2_VS_HAND`**: On `LogicCircDSL`, `MERT2_G3_BINV` beats frozen `HAND_BASELINE` by `>= +0.05` (`p_holm < 0.05`) at full-ledger ops ratio `<= 1.00`.
5. **`H5_LOGIC_META_EVAL_VS_G3`**: On `LogicCircDSL`, `G6_ADAPT_EV` beats `MERT2_G3_BINV` in hidden solve rate (`diff > 0`, `p_holm < 0.05`) AND reduces overfitting wrong rate (`wrong_diff < 0`).
6. **`H6_LOGIC_G5_VS_G4`**: On `LogicCircDSL`, `MERT2_G5_METASCHED` strictly beats `G6_ADAPT_EV` in hidden solve rate (`diff > 0`, `p_holm < 0.05`).
7. **`H7_GRID_MERT2_VS_G0_EQ`**: Blind zero-shot transfer on `Grid2DDSL`: `MERT2_G3_BINV` beats `G0_EQ_LEDGER_G3` by `>= +0.05` (`p_holm < 0.05`).
8. **`H8_GRID_MERT2_VS_V13`**: Blind zero-shot transfer on `Grid2DDSL`: `MERT2_G3_BINV` strictly beats frozen `V13_FROZEN_PREDECESSOR` (`diff > 0`, `p_holm < 0.05`).
9. **`H9_MOD_MERT2_VS_V13`**: Blind zero-shot transfer on brand-new 4th domain `ModArithDSL`: `MERT2_G3_BINV` beats frozen `V13_FROZEN_PREDECESSOR` by `>= +0.05` (`p_holm < 0.05`).
10. **`H10_MOD_MERT2_VS_HAND`**: Blind zero-shot transfer on `ModArithDSL`: `MERT2_G3_BINV` beats frozen `HAND_BASELINE` by `>= +0.05` (`p_holm < 0.05`).

## 4. Governance & Scope Boundaries
- Executed strictly under `MCPGateMERT2Guard` default-deny authorization with hash-chained receipts.
- Zero access to protected datasets (`phase3`, `lib2`) or sibling workspaces (`superorganism-v12/13/14`).
- Zero external communications or paid API calls; all results are internal (`Independent external replications: 0`).
