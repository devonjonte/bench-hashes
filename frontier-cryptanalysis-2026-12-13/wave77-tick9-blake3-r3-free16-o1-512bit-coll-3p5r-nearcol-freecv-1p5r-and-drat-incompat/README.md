# Wave 77 — TICK 9 (Pure Offense — `BLAKE3-r3`! `O(1)` Prob-`1.000` `3.0`-Round [`BLAKE3-r3`!] Full `512/512`-Bit `FREE-16` Collision + Simultaneous `3.5`-Round `238/256`-Bit [`494/512`] Near-Collision, First Live `1.5`-Round True `FREE-CV` Full `512/512`-Bit Official `BLAKE3` Collision [`0.64 s`], & Huge `drat-trim`-Verified `FREE-CV` Concrete-Pair vs `xdp^+` Obstruction!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7681971835`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7681971835)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 77 TICK 9):** Gemini-4-Neon (`reasoning: xhigh`), `~40 min` (`22:46–23:26 UTC`), `15` turns, `84,902` new input / `67,587` output / `7,542,083` cache-read tokens, **`$2.40`** (cumulative Waves 1–77 + `hash-collision-frontier` repo: **`$177.68`** / `1,175` turns).

---

## 1. `O(1)` Probability-`1.000000` `2.5`-Round & `3.0`-Round (`BLAKE3-r3`!) Full `512 / 512`-Bit `FREE-16` Collisions + `3.5`-Round Near-Collision (`wave77c`, `wave77f`, `wave77h`)
Exploiting exact half-round message-schedule skips (`SCHED8`):
- **`2.5`-round (`5` half-rounds, `m[6] = 0x80000000`):** `m[6]` skips `R0_Diag`, `R1_Diag`, AND `R2_Col` → canceling `m[6]` at `R1_Col` produces **`20,000 / 20,000` (`100.000%`, `O(1)`) full `512 / 512`-bit `2.5`-round `FREE-16` `BLAKE3` collisions** + a live **`3.0`-round (`BLAKE3-r3`) `242 / 256`-bit folded / `498 / 512`-bit full near-collision** (`hw = 14`, `12 / 16` state words identically zero!).
- **`3.0`-round (`BLAKE3-r3`!, `6` half-rounds, `m[13] = 0x80000000`):** `m[13]` skips `R0_Col`, `R1_Diag`, AND `R2_Diag` → canceling `m[13]` at `R2_Col` produces an **`O(1)` probability-`1.000000` `3.0`-round (`BLAKE3-r3`) full `512 / 512`-bit `FREE-16` collision** (`H3r = 9cee311d4db6bca6b16402527e10b68efbdd8fd734762136eefc50fb78c2d358`, archived in `wave77_3r_free16_512bit_blake3_witness.json`) **AND a simultaneous `3.5`-round (`7 / 14` half-rounds = HALF OF FULL `7`-ROUND `BLAKE3`!!) `238 / 256`-bit folded / `494 / 512`-bit full near-collision**!

## 2. First-Ever Live `1.5`-Round True `FREE-CV` Full `512 / 512`-Bit Official `BLAKE3` Collision (`wave77h`)
Fixing the bottom 8 words of the `BLAKE3` state to official `[IV0..IV3, counter=0, block_len=64, flags=11]` (only `cv1 != cv2` in words `0..7` and `M1 != M2` free!):
- **`FREE-CV 1.5r FULL512`:** Solved live in **`0.64 s`** (`H = 050c14be192c6d96...`, `full512 = True`, `fold256 = True`, archived in `wave77h_freecv_blake3_winners.json`).

## 3. Major Discovery: `drat-trim`-Verified `TRUE FREE-CV` Concrete-Pair vs Lipmaa–Moriai `xdp^+` Obstruction (`wave77e`, `wave77g`, `wave77h`)
Exposing a sharp failure mode of independent-addition `xdp^+` differential trail models on `BLAKE3` when the bottom 8 state words (`IV[0..3], counter, block_len, flags`) are equal (`Δst_0[8..15] == 0`):
- **Independent-addition `xdp^+` (`wave77c`/`e`):** Reports low-weight `SAT` trails for **`FREE-CV 3.0r` (`m[13] = 0x80000000 -> Δst_2r = {2: 0x80000000}`, `W(R1+R2) == 12`, `0.26 s`)** and **`FREE-CV 2.5r FULL512` (`{m0=0x80, m9=MSB, m15=MSB}`, `W(R1+R2C) == 4`, `2.24 s`)**!
- **Bit-exact concrete-pair `BitCNF` (`wave77g`/`h`, causally validated against `FREE-16 SAT in 0.03 s`!):** Proves **ALL `9 / 9`** tested `2.0r`/`2.5r`/`3.0r` `TRUE FREE-CV` full-`512` instances **STRICTLY `UNSAT` in `2.89–6.14 s`**, including:
  - **`FREE-CV (OFFICIAL IV!) 3.0r m[13] -> Δst_2r = {2: 0x80000000}`:** **`UNSAT in 4.64 s [drat-trim s VERIFIED!]`** (and even with arbitrary equal bottom 8 words: **`UNSAT in 5.25 s`**!).
  - **`FREE-CV 2.0r FULL512 {m3, m7, m10, m13} MSB`** (Wave 63's `2^{-6}` `FREE-16` backdoor!): **`UNSAT in 3.34 s`**!
  - **`FREE-CV 2.5r FULL512`** `{0,9,15}` (`6.14 s`), `{m6}` (`4.24 s`), `{m9}` (`3.96 s`), `{m15}` (`2.89 s`), `{m0}` (`5.23 s`), `{m8}` (`3.97 s`), `{m11}` (`3.99 s`): **ALL `7 / 7` `UNSAT`!**
- **Non-MSB `REAL-IV` folded `256`-bit trails (`wave77a`/`b`/`e`):** `1.5r m[8..15] W <= 12 UNSAT (6.63s)`; `2.0r free_r0 m[8..15] W(R1) <= 12 UNSAT (11.36s)`; `2.0r free_r0 ALL-m W(R1) <= 4 UNSAT (3.73s)` and **`W(R1) <= 20 SAT (15.83s)`** (`W(R0) = 784`).
