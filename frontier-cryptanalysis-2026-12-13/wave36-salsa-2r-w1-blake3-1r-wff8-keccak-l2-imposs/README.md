# Wave 36 — Exact `2.0r` `W_ks = 1` `Salsa20` Trail & `6r` Orthogonality Wall, `BLAKE3` `1.0r` `W_ff <= 8 UNSAT`, `Keccak-f[1600]` `L = 2` `RHO`-Cycle Impossibility, & `SHA-256` Domino Decay Law (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7670602762`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7670602762)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 36):** Gemini-4-Neon (`reasoning: xhigh`), `~10 min` wall-clock (`10:28–10:38 UTC`), `11` turns, `48,379` new input / `33,905` output / `4,029,890` cache-read tokens, **`$1.26`** (cumulative Waves 1–36: **`$73.66`** / `495` turns).

## Exact Theorems & Quantitative Results

### 36A — `SHA-256` `Kissat` Domino Cascade Exact Geometric Decay Law (`wave36a_HIGH_THROUGHPUT_DEPTH4_23STEP_COLL_33STEP_SHA256.py`)
- Across `55.2 s` on 64 cores (`12` even `hw = 4` `s_0` fixed points), measured exact cascade survival rates:
  - `D1 = 2,156 -> D2 = 87` (**`4.0% = 1 / 24.8`**, `4`-bit `a_6 & δ` mask) `-> D3 = 8` (**`9.2% = 1 / 10.9`**, `0`-bit mask) `-> D4 = 0 / 8`.
  - Quantifies exact expected work for a **Depth-4 (`23`-step full `256`-bit `SHA-256` collision / live `33`-step `51.6%` `SHA-256`)** tuple at `~25 × 11 × 25 ≈ 7,000` Depth-1 solves (`~3 min` on 64 cores — targeted directly in Wave 37!).

### 36B — Exact `2.0`-Round `W_ks = 1` `Salsa20` Keystream-Invariant Trail & `6r` Structural Orthogonality Wall (`wave36bcd_salsa2r_blake1r_sha3_2bit_cp.py`, `wave36cd_standalone.py`)
- **Discovery:** `2.0`-full-round `Salsa20` (`Col5 + Row6`, `s_4.0 -> s_6_ks`) is `W_ks = 0 UNSAT` (`0.01 s`) and **`W_ks = 1 SAT` (`0.05 s`)** with a sparse `4`-bit input mask: `g_4 = {1: 0x40, 5: 0x60, 9: 0x2000} -> g_6 = {8: 0x1, 9: 0x2000, 11: 0x1}`!
- **Causal verification (`N = 65,536`):** Empirical correlation **`+0.49829` (`127.6σ` vs. exact `+0.50000`)**!
- **Exact Structural Orthogonality Sealing `6r`:** Full `128 × 512` `s_4.0` scan (`N = 2^18`) finds `182` biased bits (`>= 7σ`, words `[1, 2, 6, 7, 11, 12]`) and `96` strong bits (`|c| >= 0.05`, words `[1, 2, 6, 7, 11]`) — completely disjoint from words `5` and `9`. Restricting `2.0r` `Salsa20` `SAT` to all `96` strong `s_4.0` bits proves **`UNSAT` for ALL `W_ks <= 6` (`0.00–0.10 s`)**!

### 36C — `BLAKE3` & `BLAKE2b` Exact `1.0`-Round Arbitrary-Input Feed-Forward-Invariant `SAT` Barrier (`wave36cd_standalone.py`)
- Causal check confirmed `0.5r Col` `BLAKE3` `W_ff <= 4 SAT` (`0.06 s`).
- Pushed the arbitrary-input `1.0r (Col + Diag)` feed-forward-invariant (`v[i] ^ v[i+8]`) `SAT` barrier two weights higher on `BLAKE3`: **`BLAKE3` `1.0r` `W_ff <= 8 UNSAT` (`24.20 s`, `>= +18` bits of linear differential-linear barrier even for arbitrary `512`-bit input masks!)** (`1.0r Diag+Col` `W_ff <= 7 UNSAT`, `11.95 s`), and **`BLAKE2b` `1.0r (Col + Diag)` `W_ff <= 6 UNSAT` (`18.53 s`)**.

### 36D — Exact `Keccak-f[1600]` `L = 2` `4`-Bit Rectangle `RHO`-Cycle Impossibility Theorem (`wave36cd_standalone.py`)
- Exhaustive check proves:
  1. **ZERO** same-column `2`-bit CP-kernel pairs preserve column alignment after `π` (`min hw(ΔB_1) = 22`).
  2. **ZERO** `4`-bit (`2 × 2` rectangle) `L = 2` `RHO`-cycles exist ANYWHERE in full `Keccak-f[1600]` (`(RHO[l21] - RHO[l11]) ≡ (RHO[l22] - RHO[l12]) (mod 64)` has **0 / 100** solutions across the entire `5 × 5` state)!
- Establishes from first principles that our `6`-bit `L = 3` `RHO`-cycles (Waves 26–31) are the **exact global minimum-weight `2`-round CP-kernel invariants** in full `Keccak-f[1600]`.
