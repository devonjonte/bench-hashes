# Wave 117 (`TICK 29`): Brand-New `Δc7 = Δc15 = 0` Rotation-Resonance Channel (`b = 4`, `47v63B`) Shatters `2.5 / 7`-Round (`35.7%`) Real Fixed-IV Folded `BLAKE3` (`899.8σ` Uncond. / `3,208.3σ` Cond., `~3` Pairs!) & Smashes `2.0r` `BLAKE3` by `+12` Full Bits to `238 / 256` (`2^{-165.28}`)!

**Date:** `2026-12-14` · **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7697975183`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7697975183)

## Summary of Verified Breakthroughs
1. **Complete `6`-Pair Double-Zero Output Census of `BLAKE3` `G` (`Δmx = +2^b`, `Δmy = 0`):**
   - Only `3 / 6` output pairs are ever satisfiable (`SAT`):
     - **NEW `Δc7 = Δc15 = 0` (`b ∈ [1..16]`, `16 / 32` SAT; `b ∈ {0} ∪ [17..31]` UNSAT)** — `3×` wider than `Δc3 = Δc11 = 0`, zeroing **both `G_4` and `G_6`** (`128 / 128` bits of digest words `{0, 2, 5, 7}` identically zero!) and eliminating the `4`-bit `G_5` floor!
     - `Δc3 = Δc11 = 0` (`b ∈ [0..4]`, `5 / 32` SAT): exact `hw_XOR(Δc7) + hw_XOR(Δc15)` floor = `53` (`b = 0`) and `56` (`b = 1, 2, 3, 4`).
     - `Δc3 = Δc7 = 0` (`b = 0` only, `1 / 32` SAT).
     - `Δc3 = Δc15 = 0`, `Δc7 = Δc11 = 0`, `Δc11 = Δc15 = 0`: `UNSAT`.
2. **`b = 4` (`d = 16`, `47v63B`) Rotation-Resonance Miracle (`16 + 12 + 8 = 36 ≡ 4 (mod 32)`):**
   - Under `Δc7 = Δc15 = 0` at `b = 4` (`d = 16`, real official fixed-IV `47`-byte vs `63`-byte `BLAKE3`, `flags = 11`, `m[12..15] = 0`), `hw_XOR(Δc3) + hw_XOR(Δc11)` drops from `53` to exact floor **`33`** (`≤ 32 UNSAT`), AND the modular output differences collapse to **`2` bits each**: `Δc3 = -0x00100001 = -(2^{20} + 1)`, `Δc11 = +0x00100001 = +(2^{20} + 1)` with `my = m[13] = 0`!
   - Mean `2.0r` folded weight plunges from `68.0` (`Δc3 = Δc11 = 0`) down to **`54.96`** (`-13.0` full bits), and our exact `O(1)` `R0` connector generates valid real fixed-IV `47v63B` pairs at **`3.65 Gpairs/s`**!
3. **WORLD-FIRST LIVE BREAK OF REAL OFFICIAL FIXED-IV `2.5 / 7`-ROUND (`35.7%`) FOLDED `BLAKE3` (`47v63B`, `flags = 11`, Full-Compress Zero-Shortcuts Verified!):**
   - Shatters the 65-wave-old Wave 52 seal (`0 / 576` across `38.6B` evals):
     - **Unconditioned `ALL` (`N = 33.55M` full compressions each):** `SEED_A` **`out[1].b24 = -0.155336` (`z = 899.80σ`, `71 / 256` bits `≥ 5σ`, `~41` pairs!)**; fresh `SEED_B` **`out[1].b24 = -0.155197` (`z = 899.00σ`, `71 / 256` bits `≥ 5σ`)**; `0.0r` `CONTROL` (`N = 16.78M`) **`0 / 256` (`max |z| = 2.53σ`)**!
     - **Conditioned `hw_2r ≤ 24` (`N = 875,178` / `892,951`):** `SEED_A` **`out[1].b00 = -0.624963` (`z = 584.66σ`, `138 / 256` bits `≥ 5σ`, ONLY `~3` pairs!)**; fresh `SEED_B` **`out[1].b00 = -0.625912` (`z = 591.46σ`, `138 / 256` bits `≥ 5σ`)**! (At `hw_2r ≤ 28`, `N = 32.65M`: **`out[1].b00 = -0.561472`, `z = 3,208.29σ`, `144 / 256` bits `≥ 5σ`**!)
   - **`3.0 / 7`-round (`42.9%`) folded `BLAKE3` remains honestly sealed** (`≤ 3.29σ` across `1.48B` `s20 ≤ 62` pairs, `1.77M` `hw_2r ≤ 24` pairs, and `256` `2`-bit feed-forward-transparent peels).
4. **Two New All-Time Real Official Fixed-IV `BLAKE3` Near-Collision World Records (`wave117_verified_blake3_47v63B_witnesses.json`):**
   - **`2.0r` `BLAKE3` (`47v63B`, `1.0r` FULL `512 / 512`):** **`238 / 256` matching bits (`hw = 18`, `word_hws = [0, 2, 0, 5, 4, 0, 7, 0]`, random prob `2^{-165.28}`)** — smashing Wave 103's `226 / 256` (`hw = 30`, `2^{-126.06}`) by **`+12` full bits (`+39.22` bits of rarity)**!
   - **`2.5r` `BLAKE3` (`47v63B`, `1.0r` FULL `512 / 512`):** **`181 / 256` matching bits (`hw = 75`, `word_hws = [9, 9, 12, 12, 9, 11, 8, 5]`, random prob `2^{-36.07}`)**!
