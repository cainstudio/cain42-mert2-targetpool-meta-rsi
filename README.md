# CAIN-42 MERT-2: Autonomous Binary-Inverse Meet-in-the-Middle, Target-Pool Meta-Evaluation, and 4-Domain Zero-Shot Transfer

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · External verification of this repository: open**

Internal confirmatory study, 16 December 2026 — advancing directly from frozen [Superorganism V13](https://github.com/cainstudio/cain42-superorganism-v13-meta-eval-transfer) (`eee366c`). The protocol, engine, all 4 domains, statistics module, and runner were frozen into [`FROZEN.sha256`](FROZEN.sha256) at `2026-12-16T02:10:25Z` **before** running 20 fresh confirmatory seeds (`201..220`, zero overlap with V13 seeds `101..120`) or touching either blind transfer domain (`Grid2DDSL`, brand-new `ModArithDSL`).

## Headline Result (30,600 Confirmatory Evaluations, 4 Structurally Distinct Domains)

**7 of 10 preregistered primary hypotheses were SUPPORTED (exact `math.comb` paired sign tests, Holm-Bonferroni corrected); 3 were NOT SUPPORTED and are preserved in full below.**

* **Conquered V13's `H1` full-ledger CPU parity failure (`StrEditDSL`):** `MERT2_G3_BINV` (`71.7%`) beat equal-ledger plain search `G0_EQ_LEDGER_G3` (`34.8%`) by **+36.97pp** (`20+/0-`, Holm $p = 0.00002$) at **`0.984×` full-ledger ops and `1.002×` full-ledger CPU** (`<= 1.05` rule PASS), and beat frozen `HAND_BASELINE` (`60.4%`) by **+11.33pp** (`19+/0-/1=`, Holm $p = 0.00002$).
* **Shattered V13's `H9` Boolean circuit wall (`LogicCircDSL`):** Autonomously discovered `XOR ↔ XOR` binary cancellative inverse meet-in-the-middle from unlabeled probes (zero human hints). `MERT2_G3_BINV` (`20.5%`) nearly **tripled frozen V13 (`7.6%`, `+12.84pp`, `20+/0-`, Holm $p = 0.00002$)** at **`0.473×` full-ledger ops and `0.515×` full-ledger CPU**, and beat frozen human-engineered `HAND_BASELINE` (`5.7%`) by **3.6× (`+14.77pp`, `20+/0-`, Holm $p = 0.00002$)** at **`0.433×` full-ledger ops and `0.310×` full-ledger CPU**.
* **Blind zero-shot transfer to a brand-new 4th unfamiliar domain (`ModArithDSL`, Symbolic Integer & Modular Arithmetic, untouched pre-freeze):** Autonomously discovered `add ↔ sub` & `sub ↔ sub` binary cancellative inverses, `neg`/`inc ↔ dec` unary inverses, commutativity (`absd, add, max, min, mul`), idempotence (`max, min`), and self-annihilation (`absd, sub`). `MERT2_G3_BINV` (`54.2%`) beat frozen V13 (`44.9%`) by **+9.32pp** (`17+/2-/1=`, Holm $p = 0.00291$) at **`0.853×` full-ledger ops and `0.697×` full-ledger CPU**, and beat frozen `HAND_BASELINE` (`36.7%`) by **+17.50pp** (`19+/1-/0=`, Holm $p = 0.00020$) at **`0.985×` full-ledger ops and `0.759×` full-ledger CPU**.
* **Blind zero-shot transfer to `Grid2DDSL`:** `MERT2_G3_BINV` (`73.3%`, `87.9%` hand-authored ARC-style) beat `G0_EQ_LEDGER_G3` (`58.2%`) by **+15.01pp** (`20+/0-`, Holm $p = 0.00002$, `1.012×` CPU). Exactness screening rightly rejected multi-color `xor_nz` as non-cancellative (zero false-positive binary inverses).
* **Honest Negatives & Unresolved Plateaus (3/10 NOT SUPPORTED):**
  1. **`H5` (Meta-Evaluator overfitting reduction on `LogicCircDSL`):** **`−0.23pp`** (`3+/5-/12=`, Holm $p = 1.000$, `wrong_diff = −0.23pp`) at `2.83×` ops / `4.91×` CPU — **NOT SUPPORTED**. Target-pool structural/probe-consensus features still could not separate spurious depth-2/3 `XOR` overfits (`76.5%` wrong) on 8/16 visible truth-table rows.
  2. **`H6` (G5 Progressive Meta-Search Scheduler on `LogicCircDSL`):** **`+0.34pp`** (`5+/4-/11=`, Holm $p = 1.000$) — **NOT SUPPORTED** (though it reduced wrong rate `76.5% → 71.4%`). Across domains, G5 grammar contraction was inconsistent: **regressed** on `StrEditDSL` (`71.9% → 66.4%`) and `ModArithDSL` (`54.7% → 48.3%`), while rising to `75.0%` (`90.2%` hand-authored) on `Grid2DDSL`.
  3. **`H8` (`Grid2DDSL` MERT-2 vs V13):** **`−0.11pp`** (`0+/1-/19=`, Holm $p = 1.000$) — **NOT SUPPORTED** (exact null because multi-color `xor_nz` is mathematically non-cancellative, so MERT-2 rightly discovered zero binary inverses on `Grid2DDSL`).

---

## 10 Preregistered Primary Hypotheses (Holm-Bonferroni Family, Seeds `201..220`)

| Hypothesis | Domain | Contrast | Diff (95% CI) | Seeds (+/−/=) | Holm $p$ | Full-Ledger Ops Ratio | Full-Ledger CPU Ratio | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---|
| `H1_STR_G3_VS_G0_EQ` | `StrEditDSL` | `MERT2_G3_BINV − G0_EQ_LEDGER_G3` | **+36.97pp** `[+34.36, +39.30]` | `20+/0-/0=` | `0.00002` | **`0.984×`** | **`1.002×`** | **SUPPORTED** |
| `H2_STR_G3_VS_HAND` | `StrEditDSL` | `MERT2_G3_BINV − HAND_BASELINE` | **+11.33pp** `[+9.44, +12.92]` | `19+/0-/1=` | `0.00002` | `1.463×` | `1.679×` | **SUPPORTED** |
| `H3_LOGIC_MERT2_VS_V13` | `LogicCircDSL` | `MERT2_G3_BINV − V13_FROZEN_PREDECESSOR` | **+12.84pp** `[+11.02, +14.66]` | `20+/0-/0=` | `0.00002` | **`0.473×`** | **`0.515×`** | **SUPPORTED** |
| `H4_LOGIC_MERT2_VS_HAND` | `LogicCircDSL` | `MERT2_G3_BINV − HAND_BASELINE` | **+14.77pp** `[+13.41, +16.25]` | `20+/0-/0=` | `0.00002` | **`0.433×`** | **`0.310×`** | **SUPPORTED** |
| `H5_LOGIC_META_EVAL_VS_G3` | `LogicCircDSL` | `G6_ADAPT_EV − MERT2_G3_BINV` | **−0.23pp** `[-1.02, +0.57]` | `3+/5-/12=` | `1.00000` | `2.829×` | `4.907×` | **NOT SUPPORTED** |
| `H6_LOGIC_G5_VS_G4` | `LogicCircDSL` | `MERT2_G5_METASCHED − G6_ADAPT_EV` | **+0.34pp** `[-0.45, +1.25]` | `5+/4-/11=` | `1.00000` | `1.053×` | `1.033×` | **NOT SUPPORTED** |
| `H7_GRID_MERT2_VS_G0_EQ` | `Grid2DDSL` | `MERT2_G3_BINV − G0_EQ_LEDGER_G3` | **+15.01pp** `[+13.30, +16.93]` | `20+/0-/0=` | `0.00002` | `1.079×` | `1.012×` | **SUPPORTED** |
| `H8_GRID_MERT2_VS_V13` | `Grid2DDSL` | `MERT2_G3_BINV − V13_FROZEN_PREDECESSOR` | **−0.11pp** `[-0.34, +0.00]` | `0+/1-/19=` | `1.00000` | `1.005×` | `1.050×` | **NOT SUPPORTED** |
| `H9_MOD_MERT2_VS_V13` | `ModArithDSL` | `MERT2_G3_BINV − V13_FROZEN_PREDECESSOR` | **+9.32pp** `[+6.25, +12.39]` | `17+/2-/1=` | `0.00291` | **`0.853×`** | **`0.697×`** | **SUPPORTED** |
| `H10_MOD_MERT2_VS_HAND` | `ModArithDSL` | `MERT2_G3_BINV − HAND_BASELINE` | **+17.50pp** `[+14.09, +20.68]` | `19+/1-/0=` | `0.00020` | **`0.985×`** | **`0.759×`** | **SUPPORTED** |

---

## Domain Summary (20 Fresh Seeds `201..220`, 30,600 Evaluations)

| Domain | `G0_EQ_LEDGER` | `RANDOM_CTRL` | `HAND_BASELINE` | `V13_PREDECESSOR` | `MERT2_G3_BINV` | `G4/G6_EV` | `MERT2_G5_SCHED` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `StrEditDSL` (1D strings) | 34.8% | 49.3% | 60.4% | 71.7% | **71.7%** (`0.984×` ops) | **71.9%** | 66.4% (regressed) |
| `Grid2DDSL` (2D grids, blind) | 58.2% | 57.1% | 70.0% | 73.4% | **73.3%** | 73.3% | **75.0%** (90.2% ha) |
| `LogicCircDSL` (4-var Boolean) | 2.3% | 3.2% | 5.7% | 7.6% | **20.5%** (`0.473×` V13 ops) | 20.2% / 20.3% | 20.6% (`71.4%` wrong) |
| `ModArithDSL` (symbolic math, blind) | 17.5% | 27.2% | 36.7% | 44.9% | **54.2%** (`0.853×` V13 ops) | **54.7%** | 48.3% (regressed) |

---

## Verification & Governance Summary
- **Offline Verifier (`verifier/verify_mert2_offline.py`):** **8/8 PASS** (`7/7` `FROZEN.sha256`, `MANIFEST.sha256`, hash-chained MCPGate receipts, mandatory status labels, exact parity over `30,600` raw rows, independent AST re-evaluation of `3,064` programs across all 4 domains on seeds `201` & `220` with `0` mismatches, exact integer `math.comb` + Holm recomputation of all 10 primary hypotheses, `28/28` adversarial PASS).
- **Tamper Suite (`verifier/tamper_test.py`):** **8/8 CAUGHT** (read-only by default so clean-room clones stay spotless).
- **Adversarial Suite (`adversarial/run_mert2_adversarial_suite.py`):** **28/28 PASS** (default-deny actions, token scoping, protected-dataset & v12/v13/v14 sibling isolation, symlink escape, tmpfs block, RAM/disk/RSS caps, receipt tamper detection, zero family leakage across all 20 seeds × 4 domains).

## Verify Offline (Zero CAIN Infrastructure Required)
```bash
git clone https://github.com/cainstudio/cain42-mert2-targetpool-meta-rsi.git
cd cain42-mert2-targetpool-meta-rsi
sha256sum -c FROZEN.sha256
sha256sum -c MANIFEST.sha256
python3 -I -B verifier/verify_mert2_offline.py
python3 -I -B verifier/tamper_test.py
```

Full technical & forensic report: [`MERT2_REPORT.md`](MERT2_REPORT.md).

## External verification of CAIN-42
[Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) signed a paid offline review of 100 public repositories (165 checks, 8 December 2026). [Darla Brown](https://zenodo.org/records/25246277) signed a reproduction of the frozen KSR-81R engine (15 December 2026; raw output not public yet). Neither covered this repository.
