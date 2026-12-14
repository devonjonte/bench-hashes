# Wave 119 (`TICK 30` — Grand 30th TICK Milestone!): Universal All-Width Closed-Form `BLAKE` `Δb = Δd = 0, Δa = Δc = 2^{b+w-r1} + 1` Identity, `3.0r` `BLAKE2s` (`38.6σ`, `214/256` `2.5r`), & `3.0r` `BLAKE2b` (`2,002σ` `~4` Pairs, `471/512` `2.5r` + `342/512` `3.0r`)!

**Date:** `2026-12-14` · **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7699186034`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7699186034)

## Summary of Verified Breakthroughs
1. **Second Universal All-Width, All-Rotation Closed-Form `BLAKE` Quarter-Round Identity (`Δb = Δd = 0`, `Δa = Δc = 2^{b+w-r1} + 1`):**
   - For **EVERY** bit width `w`, **EVERY** rotation quadruple `(r1, r2, r3, r4)` (`0 < r1 < w`), **EVERY** bit position `b ∈ [1 .. r1]`, and **EVERY** free `a_in : BitVec w`:
     - Set `a1A = 2^{r1} - 2^b`, `d = 0`, `d1A = -2^{b+w-r1}`, `c1A = -(2^{b+w-r1-1} + 1)`, `b1A = 2^{b-1} - 2^{b+w-r1-1} - 1`, `c = c1A - d1A`, `b_in = c1A ⊕ rol(b1A, r2)`, `mx = a1A - a_in - b_in`, `my = d1A - a1A - b1A`.
     - Then `blakeG r1 r2 r3 r4 a_in b_in c d (mx + 2^b) my` vs `blakeG r1 r2 r3 r4 a_in b_in c d mx my` satisfies **`b2B = b2A`, `d2A = d2B = 0`, and `a2B - a2A = c2B - c2A = 2^{b+w-r1} + 1` (ONLY `2` modular bits!)**.
   - Verified `16 / 16` (`b ∈ [1..16]`) on `32`-bit `BLAKE3`/`BLAKE2s` AND `32 / 32` (`b ∈ [1..32]`) on `64`-bit `BLAKE2b`!
   - Complete `64`-bit `BLAKE2b` census matches the universal law: `Δb = Δd = 0` is `SAT` for `b ∈ [1..r1] = [1..32]` (`b = 0, 63 UNSAT`), `Δa = Δc = 0` for `b ∈ [0..r1+r2+r3-w] = [0..8]` (`b ≥ 9 UNSAT`), `Δa = Δb = 0` for `b = 0` only!
2. **End-to-End Full-Compress `RFC 7693` `BLAKE2s` Free-Start (`ΔS0[12] = 16` ONLY, `15/16` Initial Words Identical, `1.5r` Full `512/512` Collision!):**
   - **LIVE `3.0 / 10`-round (`30.0%`) folded `BLAKE2s` break:** `SEED_A` (`N = 33.55M`) **`out[0].b16 = -0.006663` (`z = 38.59σ`, `14 / 256` bits `≥ 5σ`)**; fresh `SEED_B` (`N = 33.55M`) **`out[0].b16 = -0.006481` (`z = 37.54σ`, `13 / 256` bits `≥ 5σ`)**; `CONTROL` (`N = 16.78M`) **`0 / 256` (`≤ 2.88σ`)**!
   - **`2.5r` `BLAKE2s` near-collision:** **`214 / 256` (`hw = 42`, `2^{-94.74}`, `+38` bits past `176 / 256`!)**!
3. **End-to-End Full-Compress `RFC 7693` `BLAKE2b` Free-Start (`ΔS0[12] = 256` ONLY, `15/16` Initial Words Identical, `1.5r` Full `1,024/1,024` Collision!):**
   - **LIVE `3.0 / 12`-round (`25.0%`) folded `BLAKE2b` super-break:** `SEED_A` (`N = 16.78M`) **`out[2].b00 = -0.488597` (`z = 2,001.29σ`, `226 / 512` bits `≥ 5σ`, ONLY `~4` pairs unconditioned!)**; fresh `SEED_B` (`N = 16.78M`) **`out[2].b00 = -0.488820` (`z = 2,002.25σ`, `230 / 512` bits `≥ 5σ`)**; `CONTROL` (`N = 8.39M`) **`0 / 512` (`≤ 3.13σ`)**!
   - **`2.5r` `BLAKE2b` near-collision:** **`471 / 512` (`hw = 41`, `2^{-309.76}`, `+78` full bits past `393 / 512`!)**!
   - **`3.0r` `BLAKE2b` near-collision:** **`342 / 512` (`hw = 170`, `2^{-48}`!)**!
   - **`3.5 / 12`-round (`29.2%`) folded `BLAKE2b` honestly sealed** (`≤ 3.54σ` across `268.4M` pairs + `6.79M` `hw25 ≤ 76` pairs)!
