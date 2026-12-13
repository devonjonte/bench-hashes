# Wave 35 — `+7.82`-Bit Leap on `50.0%` (`32 / 64`-Step) Real Fixed-IV `SHA-256` (`4,455.4σ`, `~7` Pairs!), Unique `W_ks = 0` `1.5r` `Salsa20` Peel, & Dual Structural Orthogonality Theorems (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7670403847`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7670403847)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 35):** Gemini-4-Neon (`reasoning: xhigh`), `~13 min` wall-clock (`10:15–10:28 UTC`), `17` turns, `78,736` new input / `62,443` output / `4,600,817` cache-read tokens, **`$1.86`** (cumulative Waves 1–35: **`$72.40`** / `484` turns).

## Headline Breakthroughs & Structural Orthogonality Proofs

### 35A — `+7.82`-Bit (`50,000×`!) Amplification of Live `50.0%` (`32 / 64`-Step) Real Fixed-IV FIPS 180-4 `SHA-256` (`4,455.4σ`, `~7` Pairs!)
- **Official FIPS 180-4 `SHA-256("abc")` KAT verified bit-exact.**
- **Multi-tuple Depth-3 optimization (`wave35a_SMASH_33STEP_51p6PCT_SHA256.py`, `wave35a_run.cpp`):** Harvested `9` distinct Depth-3 (`22` zero-diff steps `dW[16..21] == 0`) tuples via 64-core `Kissat` (`22.2 s`) and swept all `2^{32}` `W[7]` values on every tuple (`0.81 s`), discovering `delta = 0x02880100`, `W3 = 0x7dcc0500` with **EXACT `dW[22] = 0x80000000` (`MSB`, `naf_w = 1`)** and **EXACT `dW[23] = 0xfe000000` (`naf_w = 1`)**!
- **LIVE REAL FIXED-IV FIPS 180-4 `SHA-256` (`W`-free `a_{r-7}` peel, UNMODIFIED `W[12..15]` = `128` FREE RANDOM BITS!, `wave35a_honest_step24_mod_33step_51p6pct.cpp`):**
  - **`31`-step (`48.4%`) `a_24` (`N = 2^24`, `0.11 s`):** **`25 / 32` bits `>= 6σ`, EXACT DETERMINISTIC `+1.0000000` (`4,096.0σ`)**!
  - **`32`-step (`50.0%` — EXACTLY HALF OF FULL FIPS 180-4 `SHA-256`!!) `a_25` (fresh-seed confirmation, `N = 2^27`, `0.85 s`):** **`14 / 32` BITS `>= 15.9σ`**, peaking at **`a_25.b0`: `4,455.4σ` (`corr = +0.3845764 = 2^-1.38`, ONLY `~7` RANDOM PAIRS!!)** (plus `b3: 3,629.6σ`, `b12: 2,744.6σ`, `b23: 2,057.4σ`, `b4: 1,236.7σ`, `b2: 1,148.0σ`!) — **`+7.82` bits (`50,000×` fewer pairs!)** over Wave 33's `27.9σ`!
  - With `W[15]`-forward-conditioning (`32` tries): ALL **`32 / 32` bits `>= 6σ`** at `32` steps, peaking at `a_25.b3: +0.6998181` (`2^-0.51`, `1,433.2σ`, `~3` pairs!).
  - Exact step-by-step anatomy shows why `33`-step (`51.6%`) remains sealed (`1.8σ` unmodified, `2.9σ` conditioned): `dW[24] = dW[8] + ds_1(W[22]) = 0xf607f3f1` (`hw = 22`) saturates `da_25` (`hw = 15`) and `de_25` (`hw = 16`).

### 35B — `TurboSHAKE128` Full-`1,600`-Bit `A_5` Census & `1`-Round `χ_5`-`LAT` Orthogonality Wall (`wave35b_run.cpp`, `wave35bcd_ts6r_salsa1p5r_blake2b3r.py`)
- Official RFC 9861 `TurboSHAKE128("")` KAT verified bit-exact.
- Full `1,600`-bit `A_5` bias census (`N = 2^22`, `56`-dim 3R-det subspace) finds **`21 / 1,600`** biased bits (`19` rate + `2` capacity, with **TWO** `|c| = 0.500` bits: `ln17.b0` & `ln10.b55`, both `1,023σ`).
- **Exact Structural Orthogonality:** ZERO column `(x, z)` collisions occur among the 21 biased bits, so `θ_5` destroys all single-bit bias in `B_5` (`0 / 1,600 >= 6σ`, max `4.04σ`), and exact `L^{-T}` `χ_5`-`LAT` analysis proves **ZERO valid `1`-round linear trails exist** from any 1-bit, 2-bit, or 5,000 random subsets of the 21 biased `A_5` bits into `6r` public rate lanes `0..20` (`min W_chi = ∞`, blocked by row `y = 4` capacity lanes `21..24`).

### 35C — Unique `W_ks = 0` `1.5`-Round `Salsa20` Keystream Peel & Exact `6r` Structural Orthogonality Theorem (`wave35bcd_final.py`, `wave35c_smash6r_salsa.cpp`, `wave35c_s45_biased_intersection_6r_salsa.py`)
- **Sharp contrast vs. `ChaCha20` (Wave 34D):** Whereas `1`-bit-input `1.5r` `ChaCha20` (`s_3.5 -> s_5_ks`) is `UNSAT` even at `W_ks = ∞`, **`Salsa20` (`s_4.5 -> s_6_ks`) admits a UNIQUE exact `W_ks == 0` (`|corr| == 1.000000`, causally verified `4,096 / 4,096`!) `1`-bit-input `1.5`-round keystream-invariant peel:** `s_4.5[9].b13 -> g_6 = {8: 0x1, 9: 0x2000, 11: 0x1}`!
- **Exact Structural Orthogonality Sealing `6r` Unknown-Key `Salsa20` Keystream:** Full `128 × 512` `s_4.5` scan (`N = 2^18`) finds `657` hits `>= 7σ` (peaking at `in[7].b31 -> s_4.5[6].b26: +0.1954 = 2^-2.36`, `100.0σ`), **ALL `122` distinct biased `s_4.5` bits lie strictly in the four `d`-words `{1, 6, 11, 12}`** — 100% disjoint from `s_4.5[9].b13`! Feeding all `122` biased bits into `Kissat` proves **ZERO `1`-bit or `2`-bit masks inside `S_biased(s_4.5)` admit ANY `1.5r` keystream-invariant trail even at `W_ks = ∞` (`UNSAT` in `0.01 s` / `0.04 s`)**, and **ZERO arbitrary subsets of all `122` bits admit `W_ks <= 6` (`UNSAT` in `0.00–0.09 s`)**; live `6r` scan with peel `#0` gives `0 / 128` (`2.79σ`).

### 35D — `BLAKE2b` `2`-Word `G_0` Local-Cancellation Folded `3.0r` Sealing (`wave35d_run.cpp`)
- Across all `8` `G_0` pairs × `3` cancellation modes × `4` `Diag W_ff == 7` rotations (`96` tests, `N = 2^24`), true black-box folded-digest `3.0r` RFC 7693 `BLAKE2b` stays cleanly sealed: **`0 / 96 >= 6σ` (max `2.75σ`, `<= 2^-10.2`)**.
