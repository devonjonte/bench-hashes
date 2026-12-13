# Wave 54 — `589.1σ` (`~48` Pairs!) Quarter-`G` Feed-Forward-Transparent Peel on `2.0r` (`28.6%`) Official Folded `BLAKE3` (`~294σ/key` Across `8 / 8` Keys in `keyed_hash` Mode!), `171.2σ` (`~1,145` Pairs) `33 / 64`-Step `SHA-256` Confirmation, & Live `38% → 100%` Midpoint-PNB Blind-Key-Recovery Ablation on `6r` `Salsa20` (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7673072986`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7673072986)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 54):** Gemini-4-Neon (`reasoning: xhigh`), `~10 min` wall-clock (`13:20–13:31 UTC`), `7` turns, `1,398,908` new input / `22,893` output / `3,350,526` cache-read tokens, **`$5.04`** (cumulative Waves 1–54: **`$108.55`** / `702` turns).

## Headline Breakthroughs

### 54B — `10.0×` (`100×` Fewer Pairs!) Leap to `589.1σ` (`+0.143833 = 2^-2.80`, ONLY `~48` Pairs!) on True Black-Box Folded-Digest `2.0r` (`28.6%`) Official `BLAKE3` (`wave54ab_SHA256_W23_LOCK_AND_BLAKE3_2BIT.cpp`, `wave54b_CONFIRM_600SIGMA_BLAKE3_2R.cpp`)
- Exhaustive scan of all `C(256, 2) = 32,640` `2`-bit folded-digest parities on `2.0r` official `BLAKE3` (`m[13].b31`) discovered a **quarter-`G` feed-forward-transparent peel** `(out[1].b15 ^ out[4].b08)` (cancelling `v[9].b15` inside the final `b = ror32(b^c, 7)` directly through the `v[i]^v[i+8]` fold!):
  - **Standard unkeyed fixed-IV `2.0r` `BLAKE3` (`flags = 11`, fresh `N = 2^{24}`):** **`589.1σ` (`corr = +0.143833 = 2^-2.80`, only `~48` pairs!)** vs. matched random control `0.4σ` (`+0.000093`)!
  - **Official `BLAKE3` `keyed_hash` mode (`flags = 27`, `8` fixed unknown `256`-bit secret keys, `N = 2^{22}` each):** **ALL `8 / 8` keys broken uniformly at `292.6σ–295.8σ` each (`corr ∈ [+0.142859 .. +0.144417]`, `~832σ` combined!)**!

### 54A — `171.2σ` (`~1,145` Pairs!) Fresh Confirmation of `33 / 64`-Step (`51.6%`!) Real Fixed-IV `SHA-256` (`wave54ab_SHA256_W23_LOCK_AND_BLAKE3_2BIT.cpp`)
- Fresh `N = 2^{25}` confirmation of Wave 53A's minimal `7`-bit `W[12..15]` lock (`2^{121}` valid fixed-IV pairs!): **`171.2σ` (`a_26.b14 = -0.029555 = 2^-5.08`, `8 / 32` bits `>= 6σ`, `~1,145` pairs!)**; adding `3`-bit `W[23]` `s_1`-lock gave `123.0σ` (`-0.030032`, `~1,109` pairs); `34 / 64`-step (`53.1%`) remained sealed at `1.8σ–2.6σ` up to `N = 2^{26}`.

### 54D — Live Blind-Key-Recovery Ablation of `Wave48D`: Midpoint-PNB Jumps Exact `k[4][19:16]` Recovery on `6r` `Salsa20` from `38%` (`6 / 16`) → `100%` (`16 / 16`)! (`wave54cd_TS_ALL5_AND_SALSA_ABLATION.py`)
- Head-to-head on the exact same `16` random `256`-bit keys (`0.30 s / key`):
  - **Standard `ZERO`-PNB (`0x0000`):** `k[4][19:16]` exact = **`6 / 16` (`38%`)**, `k[4][5:2]` exact = **`11 / 16` (`69%`)**.
  - **Lean-proved `MIDPOINT`-PNB (`0x8000`):** `k[4][19:16]` exact = **`16 / 16` (`100%`, `+62%` jump!)**, `k[4][5:2]` exact = **`14 / 16` (`88%`)**.

### 54C — Complete `5 / 5` Lean-Certified `6`-Bit `RHO`-Cycle `B_3` Sparsity Table (`wave54cd_TS_ALL5_AND_SALSA_ABLATION.py`)
- Across all `5` rate-fitting `6`-bit `RHO`-cycles from `Wave50C`: `hw(B_3) ∈ {54, 56, 66, 66, 66}`, `hw(B_3[0..3]) ∈ {8, 9, 10, 10, 10}`.
