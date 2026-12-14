# Wave 103 (TICK 22): World-Record `226 / 256`-Bit (`hw = 30`, `2^{-126.06}`) Real Official Fixed-IV `2.0r` `BLAKE3` Near-Collision + Universal All-Width `G(a, -1, 0, 0; -a, 0)` Bitwise-NOT Identity + Exact `5/32` `b ∈ {0..4}` Window!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7690994756`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7690994756)
- **Spend delta:** `$4.28` / `32` turns (Cumulative Waves 1–103 + public repo: `$242.32` / `1,678` turns)

## 1. Headline Breakthroughs

1. **Universal All-Width, All-Rotation `BLAKE` `G(a, -1, 0, 0; -a, 0)` Bitwise-NOT Annihilation Identity (`wave103p`–`s`):**
   - For **every** bit width `w`, **every** rotation quadruple `(r1, r2, r3, r4)`, and **every** `a ∈ Z / 2^w Z`:
     - `G(a, -1, 0, 0; -a, 0)     = (-1, -1, -1,  0)`
     - `G(a, -1, 0, 0; -a + 1, 0) = (-1,  0, -1, -1)`
   - Simultaneously annihilates **`Δa2 = Δc2 = 0`** (`Δc3 = Δc11 = 0` in `R1_Col G_3`), while forcing **`c7: -1 → 0` (`Δc7 = +1 mod 2^{32}`!)** and **`c15: 0 → -1` (`Δc15 = -1 mod 2^{32}`!)** — reducing random `min hw(G_6)` by `15` full bits (`48 → 33`)!
2. **Double World Record on 100% Real Official Fixed-IV `2.0`-Round (`2/7`) `BLAKE3` (`62v63B`, `wave103r`/`s`):**
   - Connecting `G_3(0x80000003, 0xffffffff, 0, 0; 0x7ffffffd, 0)` to official `BLAKE3` `IV` (`lenA=62, lenB=63, flags=11`) and gating our `64`-core OpenMP sweeper directly on exact `hw5 == 4` (`1.89B` equiv pairs/s, `123.41B` equiv pairs / `30.85B` exact `hw5 == 4` pairs in `65.13 s`) shattered our Wave 97 `224/256` (`hw = 32`, `2^{-120.36}`) record twice:
     - First **`225 / 256` (`hw = 31`, `2^{-123.18}`)** in `9.95 s`,
     - Then **NEW WORLD RECORD `226 / 256` (`hw = 30`, `2^{-126.06}`, `word_hws = [7, 1, 8, 1, 1, 5, 1, 6]`)** — `+2` bits past Wave 97 (`224/256`), `+9` bits past Wave 87 (`217/256`), with all 4 odd folded words `{1, 3, 4, 6}` pinned at the exact `drat-trim` floor `1 + 1 + 1 + 1 = 4`!
3. **Exact `5 / 32` Single-Bit Window & `hw ≥ 53` Floor for `Δc3 = Δc11 = 0` (`wave103o`):**
   - Across all `32` power-of-2 differences `d = 2^b` (`b = 0..31`), `Δc3 = Δc11 = 0` in `BLAKE3` `G` is **`SAT` iff `b ∈ {0, 1, 2, 3, 4}` (`5/32`)** and **`UNSAT` in `0.006 s` for all `27/32` `b ∈ [5..31]`**; for `d = 1`, `hw(Δc7) + hw(Δc15) ≤ 52` is `UNSAT` in `0.24 s`.
4. **`SHA-512` `8`-Bit-Window `S0Solver64` & `Ch`-Correlation Diagnosis (`wave103a`–`l`):**
   - Proved exact `W[13]` orthogonality (`[24, 26, 28]` only!) and `0/128` single-bit `dW[24]` via `W[15]` alone on Wave 95's `dW[23]=dW[25]=0` witness; lifted `SHA-512` `D2+Maj6` throughput **`380×` (`8 → 3,046` `w5`/min)** via our `16.7`-μs `8`-bit-window `S0Solver64` while causally diagnosing the `Ch`-induced sibling `dW6` correlation (`dW6 & 0xf == 0x6`).
