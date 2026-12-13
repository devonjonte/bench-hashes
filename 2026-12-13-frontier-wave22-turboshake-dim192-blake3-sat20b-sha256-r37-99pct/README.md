# Wave 22 — Concrete Real 1-Block `dim_2r = 193` `TurboSHAKE128` / `SHAKE128` Linear Structure (`9 / 12` = `75.0%` Zero-Sum!), LIVE `SAT`-Synthesized `20`-Bit `LAT_w = 1` `2.5r` `BLAKE3` `DL` (`19.8σ`), `99.2%` (`127 / 128`) `SHA-256-r37` `n_eq = 3` `UNSAT`, & `ChaCha` `6r` `c`-Register `LAT` Floor (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7666942163`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7666942163) (`2026-12-13 05:46 UTC`).
**Scope:** Exclusively `ChaCha`, `BLAKE3` (`BLAKE2s`), `BLAKE2b`, `SHA-256`, and `SHA-3` (`SHAKE128` / `TurboSHAKE128`).

## Provenance & Resource Spend (Wave 22 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` + `cadical`
- **Wall-clock time:** `~5.3 min` (`2026-12-13 05:46–05:52 UTC`)
- **Agent turns:** `~4` turns
- **Token usage:** `~34K` new input tokens, `~27K` output tokens, `~1.9M` cache-read tokens
- **Approximate LLM cost:** **`~$0.76`**

---

## Wave 22 Results (5-Family Deep Frontier)

### 1. Wave 22D (`SHA-3` / `TurboSHAKE128` / `SHAKE128`) — **BREAKTHROUGH: Concrete Real 1-Block `167`-Byte `dim_2r = 193` `2`-Round Linear Structure (`9 / 12` = `75.0%` of Full `TurboSHAKE128` Zero-Sum!) (`wave22d_turboshake128_dim129_plus.py`)**
- Activating all `5` columns `(x, (0, 2))` (`x = 0..4`) inside RFC 9861 `TurboSHAKE128` / FIPS 202 `SHAKE128`'s 21-lane rate (`c = 4` zero capacity lanes + `0x9F` padding byte) is **100% consistent** up to `m_extra = 64` (all 64 slices of the 5th column!), yielding **EXACT `dim_2r = 193`**!
- **Causal verification:** 2nd-order finite difference = **`0 / 1,600`** across basis pairs on BOTH real `TurboSHAKE128` (`RC[12..13]`) AND real `SHAKE128` (`RC[0..1]`).
- **Algebraic consequence:** Since `dim_2r = 193 >= 129`, real 1-block `167`-byte RFC 9861 `TurboSHAKE128` admits an **exact all-`1,600`-bit `9 / 12`-round (`75.0%` of full `TurboSHAKE128`!) zero-sum at `dim = 129`** (with `64` extra free linear dimensions to spare!).

---

### 2. Wave 22B (`BLAKE3` / `BLAKE2s`) — **Cross-ARX Transfer Confirmed: LIVE `19.8σ` (`2^-8.69`, `0.14 s`!) Pure Linear-Mask `2.5r` `BLAKE3` `DL` (`wave22b_blake3_blake2b_sat_2hr_cLSB_dl.py`, `wave22b_b3_live.cpp`)**
- Exported Wave 21A's exact **`LAT_w = 1` `c`-register `2`-half-round (`1.0`-full-round!) `20`-bit linear mask** directly from `ChaCha` to `BLAKE3`:
  - Exhaustive all-bit `BLAKE3` `c`-register scan found `Δs[8].b28 -> s_1.5[10].b0` (`c = 0.0090`) and `SAT` synthesized an exact `1.0`-full-round `LAT_w = 1` (`20`-bit) linear mask!
  - **Live real `BLAKE3` `2.5r` (`N = 2^26`, `0.14 s`):** **`emp = +0.0024159` (`|corr| = 2^-8.69`, `19.8σ`!)** — a **pure `20`-bit linear output parity mask** (zero quarter-round peeling required!).
  - `3.0r` `BLAKE3` drops cleanly to noise (`0.4σ`, `N = 2^29`), and `1.5r -> 3.0r` `3`-half-round `LAT` is `UNSAT <= 10`.

---

### 3. Wave 22C (`SHA-256`) — **`99.2%` (`127 / 128` Sub-Cubes!) of `SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`) Proved `UNSAT` (`wave22c_sha256_r37_cube3_64core.py`)**
- 64-core sub-cube split of the sole surviving `cube = 3` (`v450=1, v1090=1, v451=0`) on `[1091, 452, 1092, 453]` proved **`15 / 16` sub-cubes `UNSAT` in `30 s`** for BOTH `p0` and `p1` — leaving ONLY **`1 / 128` (`0.78%`!)** of the entire `SHA-256-r37` `n_eq = 3` search space! (Closing that final `0.78%` in Wave 23!)

---

### 4. Wave 22A (`ChaCha`) — **Global `128`-Bit Optimal `5`-Round `ChaCha` `DL` (`56.5σ`, `2^-7.18` in `0.14 s`) + `3`-Round `c`-Register `LAT` Defensive Floor `UNSAT <= 12` (`wave22a_chacha_6r_breakthrough.py`)**
- Exhaustive all-128-bit `c`-register scan pinned global max `Δin[15].b13 -> s_3[9].b0` (`0.0274`), giving live `5`-round `ChaCha` `DL` at **`2^-7.18` (`56.5σ` in `0.14 s`)**, while `kissat` proved **no `3`-round (`s_3 -> s_6`) linear trail starting from `s_3[9].b0` has `LAT_w <= 12` (`UNSAT` for `w = 4, 6, 8, 10, 12`!)** — pointing directly to `3.5r + 2.5r` (`s_{3.5} -> s_6`) for live `6`-round `ChaCha` `DL` in Wave 23!
