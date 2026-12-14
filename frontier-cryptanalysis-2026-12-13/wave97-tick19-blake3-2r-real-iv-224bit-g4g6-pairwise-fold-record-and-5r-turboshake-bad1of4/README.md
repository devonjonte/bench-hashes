# Wave 97 (TICK 19 — Pure Offense): World-Record Live `224 / 256`-Bit (`hw = 32`, `2^{-120.36}`) Real Official Fixed-IV `2.0`-Round `BLAKE3` (`62v63B`) Near-Collision via `G_4 + G_6` Pairwise-Fold Cancellation & Exact `hw = 0` (`128/128`) `R1` Annihilation!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7688715113`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7688715113)
- **Spend delta:** `$2.27` / `24` turns (Cumulative Waves 1–97 + public repo: `$224.11` / `1,534` turns)
- **Independent KAT verification:** `wave97h_VERIFY_224BIT_BLAKE3_RECORD.py` verified full `7`-round official `BLAKE3("")[0] == 0xb94913af`, the `224/256` real fixed-IV witness (`1.0r` exact full collision + `2.0r` `hw = 32`), and the exact `hw = 0` `G_3 + G_4 + G_6` pairwise-fold cancellation bit-exact!

## 1. Headline Breakthroughs

1. **Discovery of `G_4 + G_6` Pairwise-Fold Cancellation on `BLAKE3` (`Δc3 = Δc11 = 0`, `wave97a`/`b`):**
   - In `BLAKE3` `R1_Diag`, zeroing `Δc3 = Δc11 = 0` (`SAT` for `d ∈ {1, 2, 4, 8, 16}` in `0.06–0.10 s`, `UNSAT` at `d = 32` in `0.01 s`) kills `G_7` identically (`0`), reduces `G_5` to `Δmy = -1` (exact floor `hw = 4` = `[1, 1, 1, 1]` on digest words `{1, 3, 4, 6}`), AND makes **`G_4(0, 5, 10, 15)` and `G_6(2, 7, 8, 13)` touch the EXACT SAME four digest words `{0, 2, 5, 7}`** (`out[0]=s[0]^s[8]`, `out[2]=s[2]^s[10]`, `out[5]=s[5]^s[13]`, `out[7]=s[7]^s[15]`)!
   - `32`-seed parallel `Kissat` (`wave97b`) solved **EXACT `hw == 0` (`128 / 128` matching on `{0, 2, 5, 7}`!!)** in **`8.10 s`** (`seed = 9722`, `wave97b_G4G6_HW0_SOL.json`) — proving `252 / 256` (`hw = 4`) is algebraically achievable on `R1`!
2. **NEW WORLD-RECORD LIVE `224 / 256`-BIT (`hw = 32`, `word_hws = [9, 1, 6, 1, 1, 5, 1, 8]`, EXACT RANDOM PROB `2^{-120.36}`) REAL OFFICIAL FIXED-IV `2.0`-ROUND `BLAKE3` (`62` B vs `63` B, `flags = 11`) NEAR-COLLISION (`wave97c`/`f`/`h`):**
   - Connecting `wave97b`'s `Δc3 = Δc11 = 0` `G_3` (`dc7 = 0xfe007fff`, `dc15 = 0xffffffff`) to real official fixed-IV `BLAKE3` (`connect_r0_real_iv` in `0.057 s`, `mA[15] = 0x0000260a`, valid `62B/63B` padding!) and sweeping `2^{36} = 68.72B` closed-form `(m[8], m[10]) -> (m[9], m[11])` pairs in `44.05 s` (`1.560 BILLION` pairs/sec!) hit **`224 / 256` (`hw = 32`)** (`+7` full bits past our Wave 87 `217/256` real-IV record, `+39` bits past Wave 83's `185/256`, and `+20` bits past Wave 83's `TRUE FREE-CV` `204/256`!).
3. **`1`-Block `5`-Round `TurboSHAKE128` Multi-`max_hw2` `64`-Core Hunt (`wave97g`):**
   - Scanned `960` seeds across `max_hw2 ∈ {155, 170, 195, 215, 235}` (`417` SAT), reducing `Q`-eliminated `pure_u` dependencies from `12` down to **`deps = 4, bad = 1`** (`mh2 = 170, seed = 267888`) and **`deps = 5, bad = 1`** (`mh2 = 195, seed = 295811`).
   - Ablation on `seed = 267888` proved `bad = 1/4` persists identically under `pad = 0x9F`, `NO_PAD` (`2`-block), and `NO_RC0` — pinpointing the `1`-bit obstruction directly to `χ_0`/`χ_1` fiber constants rather than padding or `RC[0]`.
