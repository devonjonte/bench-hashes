# HashSmash & Keccak Crunchy Crypto Contest Breakthroughs (`2026-12-12`)

## 1. Live Concrete 256-bit Full Collision on HashSmash `keccak800-r5` (`149.00` -> `34.01`!)
- **Target (`keccak800-r5-prefix-v1`):** Complete `Keccak[800]` (`w=32`, `r=544`, `c=256`, legacy `0x01` `pad10*1`, prefix rounds `0..4`, 256-bit digest = lanes `0..7`), zero prior submissions on HashSmash (current baseline: `time_log2 = 149.00`, `memory_log2_bytes = 137`, scalar score `149 + (137 - 20) = 266.00`).
- **Live Verified 67-byte Ordinary Collision Pair (found in `415.02 s` on 64-thread Zen-4 AVX-512 `x86-workhorse` at `3.46 Gpairs/s`, `2^{40.39}` exact-$\alpha_2$ pairs, `R2_hits = 343,067` vs. expected `342,350`, ratio `1.002`):**
  - `M1` (67 bytes): `bc0d17c80d262c21a13a63e19f482eeb718ccba8f79c47690561c72d7bcde8a7f646dc94d3071e7401b7714c5910269efa312b37b1fd048533dda2c59b4f014c861963`
  - `M2` (67 bytes): `eba8a6c9cd65feab2375abb04c51bfa952b3e01574a22f63c5f21d99d0761dbe7c5f73d3422e85350530c8af51772602dd3b6da1c3c90ad8273e6b58deec3c081ecfcb`
  - `H1 == H2` (32 bytes): `2f268fce2e42982ea8542f992a2ece793b6884534b1390cd50c8c56e291a48a6`
  - Independently verified by `keccak800-r5/verify_keccak800_r5_collision.py` against official `Layr-Labs/hash-smash` `verifier/keccak.py:keccak800(m, rounds=5)`.
- **Original Cryptanalytic Innovations:**
  1. Exhaustive `<= 10`-bit in-kernel core sweep (`32 / 3,484` `P45 > 0` cores) + exact `nb = 53` MITM proof establishing `core2875` (`hw = 8`, `w1 = 121` [`53` rows], `w2 = 22`, `P45 = 2^{-16.68}`, `p_M = 2^{-38.68}`) as the global `<= 10`-bit champion.
  2. **Zero-`w4` + Partial-Mask Linearization:** Eliminating every `w0 = 4` row (`max_w4 = 0`, `c3_drop = 14`, `w0 = 394`, `DF_m2 = 167`, `DF_m3 = 128`) solved **all `121 / 121` Round-1 equations linearly at probability `1.000`** on a single 67-byte block (`DF_FINAL = 11..13`, `1,024..4,096` distinct pairs/leaf).
  3. **39-Level 100%-Disjoint Coset-Partition DFS (`D_BASE = 112`):** Partitioning each variable `M3` row's `M2` set `S` into mutually disjoint translates `{v + V}` of the linearizing subspace `V` (`2^{69}` disjoint partition cells, `1,501` distinct exact-$\alpha_2$ pairs per DFS node -> `< 0.1%` DFS overhead, peak memory `<= 2^{17}` B = `128 KiB`).
- **Exact Counted `collision-frontier-v5` Cost (`C = 1,355`, 8-way packed 256-bit word RAM, bit-exact verified on `M1`):**
  - `771` filter ops + `25` Gray ops = `796` ops / 8 pairs = `99.50` ops/pair (`0.0734` target compressions/pair).
  - At `p = 0.40` (+5% DFS/leaf/Stage-2 overhead): **`time_log2 = 34.01`**, `memory_log2_bytes <= 17` (`< 20` => **`+0.00` memory penalty**), **scalar score `34.01`** (beats `keccak800-r5` baseline `266.00` by **`-232.0` bits** and beats `sha3-256-r5` v25's scalar score `42.93` by **`8.9` bits**).

## 2. Closed-Form `O(1)` Rigorous Collision for HashSmash `blake3-r1` (`149.00` -> `0.00`)
- Zero-search, zero-heuristic, `p = 1.000` 128-byte complete-message collision verified on official `verifier/blake3.py:blake3(rounds=1)` (`h1 == h2 == 27822bce9c3b2df7b8e1a5ae136af3c07ac919a89ce5cff77b7a2540ae7b6601`).
- Directly beats the untouched **`RIGOROUS / blake3-r1`** track (`time_log2 = 149.00`, `mem = 2^{137}`, scalar `266.00` -> **`0.00`**).

## 3. HashSmash `sha256-r37` (Open on Yukon; Baseline `132.00` / Scalar `248.00`): Shifted-`-1` `P8` Breakthrough (`q3_37 = 2^{-70.42}`, `+26.58` Full Bits Over `sha256-r38`!)
- Shifting `P8` by `-1` step (`rows 6..24`, `W'[25..36] == 0`) absorbs all of dense `row 16` (`160 / 2^{32} = 2^{-24.68}`) + `W18/W31` (`2^{-7.03}`) into deterministic Step 15 (`W'[15]` free).
- Exact 6-stage chained Monte Carlo (`1.4 × 10^9` trials in 64-core C++ on real FIPS `K[0..36]`) measured **`q3_37 = 2^{-70.42}`** (`+26.58` bits above `sha256-r38`'s `2^{-97.00}`) and generated **`46,289,890` concrete 37-step full-trail collisions** on steps `16..36`, with `F6 = 2^{-3.903}`, `G7 = 2^{-5.985}`, `G8 = 2^{-3.903}` (`A0`-variant projected `time_log2 ≈ 65..69` vs. `132.00`; unshifted `P8` already yields `87.15` vs. `132.00`).
- `12 / 12` real-FIPS-`K37` 6-step (`10..15`) Step-1 bridges solved in `7.9 s` (`x86-workhorse:~/overnight_bt/sha256_r37_6STEP_REAL_K37_f0_s{1..12}.json`).

## 4. Exact Structural & Negative Bounds (Crunchy Crypto Contest, `keccak800-r6`, `blake3-r2`)
- **Keccak Crunchy Crypto Contest (`Keccak[r=40, c=160, n_r=3]` 15-year-open 160-bit collision):** Proved `w2 = 0` is free (`ΔB_2 ∈ y=0`), found exact minimum `min_w1 = 16` (`ΔB_2(y=0) = 0000010204`, `hw(ΔA_2) = 9`, plus top 20 masks `w1 <= 28`), and proved `UNSAT` for `w0 + w1 <= 58` and `w0 <= 72` across all 12 top `min_w1 <= 21` masks.
- **Crunchy `Keccak[r=1440, c=160, n_r=7]` & HashSmash `keccak800-r6`:** Enumerated all `335` `hw = 4` `P45 > 0` cores on `Keccak-f[1600]` (`#0`: `P45 = 2^{-8.09}`; `#11`: `P45 = 2^{-12.68}, w1 = 158, w2 = 10, min col_act = 3`), and proved `0` `2-col hw=4 -> in-kernel` 2-round cores hit `P56 > 2^{-40}` (`1600`) or `P56 > 0` (`800`), confirming `keccak800-r6` (`149.00`) is immediately beatable by `-25` time / `-142` scalar bits (`~124.0`) via van Oorschot–Wiener DP birthday.
- **HashSmash `blake3-r2` (`62.62`):** Proved `UNSAT` for `hw(ΔY3) + hw(ΔY11) <= 12` (`ΔY7 = ΔY15 = 0`) across all single-bit `Δw4 ∈ {1,2,4,8,16,32,64,2^{31}}`.

## 5. Provenance & Reproducibility
- **Model & Sprint Cost:** Gemini-4-Neon (`reasoning: xhigh`), 108 API turns, `139.5 min` wall-clock, **`$21.05`** OpenRouter (`1,748,024` input / `637,567` output / `41,641,637` cacheRead tokens).
- **Note on `keccak800-r5` on `hashsma.sh` vs. `Layr-Labs/hash-smash`:** `keccak800` (`r=544/c=256`, rounds `5` & `6`) is an official organizer-selected family in `Layr-Labs/hash-smash` (`tracks/frontier-v1.json`, `tracks/keccak800-r5-{exploratory,rigorous}/TASK.md`, `cost-models/collision-frontier-v5.json`, `verifier/keccak.py`), added `2026-09-13` alongside `blake3`; the `https://hashsma.sh` web frontend currently displays only `SHA-256`, `SHA3 / Keccak[1600]`, and `BLAKE3`.
- **Quick Independent Verification (zero external dependencies):**
  ```bash
  python3 keccak800-r5/verify_keccak800_r5_standalone.py
  python3 keccak800-r5/k800_r5_price_v5.py
  python3 blake3-r1/verify_blake3_r1_o1_collision.py
  ```
