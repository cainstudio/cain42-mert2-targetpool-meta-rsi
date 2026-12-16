# CAIN-42 MERT-2 — Technical & Forensic Report

**Mandatory Scientific Status:**  
`AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`

## 1. Advancement From Frozen V13 (`eee366c`)
MERT-2 resumed directly from V13's exact forensic diagnosis of its 4 failed hypotheses (`H1`, `H6`, `H9`, `H10`) and executed a frozen 20-seed (`201..220`), 4-domain confirmatory study (`30,600` evaluations; `816.8s` wall, `197.3s` CPU, `366.27 MB` peak RSS, `$0.00` external API cost).

### What Improved Measurably Over Frozen V13 & Human Baselines
1. **Autonomous Binary Cancellative Inverse Discovery (`H3`, `H4`, `H9`, `H10` ALL SUPPORTED):**
   - By probing strided non-constant unlabeled input vectors for exact binary cancellation (`inv(fwd(a, b), a) == b` or `inv(a, fwd(a, b)) == b`), MERT-2 autonomously discovered:
     - `LogicCircDSL`: `XOR ↔ XOR (y_a)` — lifting solve rate from frozen V13 **`7.6% → 20.5%`** (`+12.84pp`, `20+/0-`, Holm $p = 0.00002$) at **`0.473×` full-ledger ops and `0.515×` full-ledger CPU**, and beating frozen `HAND_BASELINE` (`5.7%`) by **`+14.77pp`** (`20+/0-`) at **`0.433×` ops and `0.310×` CPU**!
     - `ModArithDSL` (brand-new 4th blind domain, untouched pre-freeze): `add ↔ sub (y_a)` and `sub ↔ sub (a_y)` (alongside `neg`/`inc ↔ dec` unary inverses, 5 commutative ops, 2 idempotent ops, 2 self-annihilating ops, 10 unary pruning rules) — lifting solve rate from frozen V13 **`44.9% → 54.2%`** (`+9.32pp`, `17+/2-/1=`, Holm $p = 0.00291$) at **`0.853×` full-ledger ops and `0.697×` full-ledger CPU**, and beating frozen `HAND_BASELINE` (`36.7%`) by **`+17.50pp`** (`19+/1-/0=`, Holm $p = 0.00020$) at **`0.985×` ops and `0.759×` CPU**!
     - `Grid2DDSL` (blind): exactness screening automatically rejected multi-color `xor_nz` because `xor_nz(1, 2) = 0` is non-cancellative (zero false-positive binary inverses), while `MERT2_G3_BINV` (`73.3%`, `87.9%` hand-authored) beat `G0_EQ_LEDGER_G3` (`58.2%`) by **`+15.01pp`** (`20+/0-`, Holm $p = 0.00002$, `1.012×` CPU).
2. **Full-Ledger Ops AND CPU Parity Achieved on Source Domain (`H1`, `H2` SUPPORTED):**
   - `MERT2_G3_BINV` (`71.7%`) beat `G0_EQ_LEDGER_G3` (`34.8%`) by **`+36.97pp`** (`20+/0-`, Holm $p = 0.00002$) at **`0.984×` full-ledger ops and `1.002×` full-ledger CPU** (fixing V13's `1.080×` CPU miss), and beat `HAND_BASELINE` (`60.4%`) by **`+11.33pp`** (`19+/0-/1=`, Holm $p = 0.00002$).

## 2. Forensic Analysis of Remaining Negatives & Regressions (`3/10` NOT SUPPORTED)
1. **`H5_LOGIC_META_EVAL_VS_G3` (`−0.23pp`, Holm $p = 1.000$ — NOT SUPPORTED):**
   - **Critical finding:** While binary-inverse meet-in-the-middle nearly tripled `LogicCircDSL` true solves (`7.6% → 20.5%`), it also increased visible-pass/hidden-fail false positives from `40.9%` to **`76.7%`** (because `XOR(e1, e2)` matches almost any 8-bit partial truth-table target!).
   - Target-pool diversity + 8 structural/probe-consensus features failed to separate true generalizing circuits from spurious depth-2/3 `XOR` overfits (`76.5%` vs `76.7%` wrong, `−0.23pp` solve diff) while inflating CPU `4.9×`.
   - **Why:** In `LogicCircDSL`, `informative_learn_pools` was `0` on several seeds because `learn` tasks hit depth-2 `XOR` overfits that all failed `hidden` (no generalizing candidate inside the pool!). You cannot re-rank a pool that contains **zero** generalizing circuits!
2. **`H6_LOGIC_G5_VS_G4` (`+0.34pp`, Holm $p = 1.000$ — NOT SUPPORTED; Cross-Domain Regressions Preserved):**
   - `MERT2_G5_METASCHED` (grammar contraction into High-Yield Core Tier) showed **domain-dependent instability**:
     - `Grid2DDSL`: improved `73.3% → 75.0%` (`90.2%` hand-authored ARC-style!)
     - `LogicCircDSL`: `+0.34pp` (n.s.), cut wrong rate `76.5% → 71.4%` (`−5.1pp`)
     - `StrEditDSL`: **REGRESSED** `71.9% → 66.4%` (`−5.5pp`)
     - `ModArithDSL`: **REGRESSED** `54.7% → 48.3%` (`−6.4pp`)
   - **Root cause:** Contracting `core_u` to 55% of primitives based on 12 learn families starved disjoint held-out test families that relied on primitives absent from the learn families (classic family-shift overfitting of Tier-1 grammar contraction!).
3. **`H8_GRID_MERT2_VS_V13` (`−0.11pp`, `0+/1-/19=`, Holm $p = 1.000$ — NOT SUPPORTED):**
   - Informative null: exactness screening rightly found zero exact binary cancellative inverses on multi-color `Grid2DDSL`, so MERT-2 gracefully reduced to V13's unary inverse + algebraic stack (`73.3%` vs `73.4%`).

## 3. Next Highest-Value Research Direction (`MERT-3` Backlog)
1. **Conquering `H5` (True Anti-Overfitting Evaluation Under Partial Supervision):**
   - **Root cause diagnosed above:** `XOR(e1, e2)` meet-in-the-middle fired at Cost 2 and terminated search BEFORE concise non-XOR circuits were even generated, leaving zero generalizing candidates in the pool!
   - **Principled fix for MERT-3:** Introduce **Complexity-Budgeted / MDL-First Meet-in-the-Middle Acceptance** (a binary-inverse hit `(fwd_bop, e1, e2)` is placed in a **deferred candidate buffer** rather than stopping forward search whenever `low_card` holds, OR accepted early ONLY if its expanded AST size is strictly below a calibrated MDL threshold + passes leave-one-out / stability verification!) AND test **Active Counterexample / Structural-Complexity Scoring** directly on `LogicCircDSL` & `ModArithDSL`!
2. **Conquering `H6` (Safe Second-Order Meta-Discovery Without Family-Shift Regression):**
   - Never hard-drop primitives in Tier-1 (`core_u` contraction caused `−5.5pp` / `−6.4pp` regressions under family shift!). Instead, investigate **Soft Multi-Armed Bandit / Thompson Operator Scheduling** or **Autonomous Sub-Goal Decomposition Discovery (e.g., discovering distributive/factoring laws like `AND(a, OR(b,c))` or prefix/suffix string splitting)** evaluated via leave-family-out CV strictly inside `learn`!
3. **External Independent Replication:** Remains `0` (all MERT-2 results are internal confirmatory evidence). Clean-room verification runs offline in <20 seconds with zero CAIN dependencies.
