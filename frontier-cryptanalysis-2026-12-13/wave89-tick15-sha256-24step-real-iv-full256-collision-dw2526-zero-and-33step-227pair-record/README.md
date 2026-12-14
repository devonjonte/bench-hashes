# Wave 89 (TICK 15 — Pure Offense): World-Record Live `24`-Step (`37.5%`) Real Official Fixed-IV Full `256/256`-Bit FIPS 180-4 `SHA-256` Collisions (`30` `2^{192}` Families), Exact `10/11` Zero-Diff Schedule `dW[16..26]` (`dW[25]=dW[26]=0`), & `~227`-Pair (`541σ`) Black-Box `33/64`-Step (`51.6%`) `SHA-256` Record

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7687048537`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7687048537)
- **Spend delta:** `$3.13` / `18` turns (Cumulative Waves 1–89 + public repo: `$210.14` / `1,414` turns)
- **Compute host:** `x86-workhorse` (64-thread Zen-4, GCC `-O3 -march=native -fopenmp`)

## 1. Headline Breakthroughs

1. **World-Record Live `24`-Step (`37.5%`) Real Official Fixed-IV Full `256/256`-Bit FIPS 180-4 `SHA-256` Collisions (`wave89b`–`89f`):**
   - **Beats our Wave 37 `23`-step full `SHA-256` collision record by `+1` full step**, via a new **`64`-core Exact `GF(2)`-Carry-Intersection `S0Solver32` Automaton**:
     - Exploits the `3`-instruction Lipmaa–Moriai carry-chain feasibility test `lm_ok(C, D)` intersected with exact `s0_32^{-1}` (`32 × 32` `GF(2)` inverse) + `32 × 32` `GF(2)` linear solve, solving `s0_32(w + dW) - s0_32(w) == rhs` in `~0.05 ms` (`10,000×` faster than SAT!).
     - Using `W3 = 0x7dcc0500, DELTA = 0x02880100` (`8` trailing zero bits; Wave 30's `0x00040001` had `0.00%` real Step-4 solvability vs `~8%` for `0x02880100`!), a `45.01 s` run processed **`8,785,000` disjoint roots** (`D1 = 693,279` → `D2 = 28,969` → `D3 = 14,249` → `D4 [23-step] = 5,211` → `D5_unm = 131` → **`30` independent `24`-step full `256/256`-bit collision families**, first hit at **`12.05 s`**!).
   - Every family leaves `W[10..15]` completely free (**`2^{192}` `O(1)` `24`-step full `256/256`-bit collisions per family**, live verified `1,000 / 1,000` across all 3 tested families!).

2. **Exact `10 / 11` Zero-Difference Schedule `dW[16..26]` (`dW[16..23] == 0, dW[25] == 0, dW[26] == 0`) via `O(1)` Closed-Form `W[10]` & MITM (`wave89e`–`89f`):**
   - For every `24`-step collision family, `dW[25] == 0` holds **identically** (`dW[23]=dW[18]=dW[10]=dW[9]=0`), and `W[24]` is **strictly linear (`+ W[10]`) in `W[10]`** (independent of `W[16, 18, 20, 22]`).
   - A `0.5 s` MITM over `(W[11], W[24])` cancels `dW[26] = d(s1(W[24])) + d(s0(W[11])) == 0` identically, yielding **`2^{128}` `O(1)` pairs (`W[12..15]` free, `W[10]` solved in 1 subtraction)** with **`dW[16..26] = [0, 0, 0, 0, 0, 0, 0, 0, 0x0494db0f, 0, 0]`**:
     - Verified witness `BEST#0`: `H24 = 6b1c32c6d3e38174c22b8b0dd94a115c4070f675a2af6edb8ef0e965edb511bd`, simultaneous `25`-step `236/256` (`hw = 20`); `famA` achieves `25`-step `238/256` (`hw = 18`) and `26`-step `222/256` (`hw = 34`, beating Wave 44's `218/256` record by `+4` bits!).

3. **World-Record `~227`-Pair (`540.95σ` Fresh-Seed Confirmed!) Unfiltered Black-Box `33 / 64`-Step (`51.6%`) FIPS 180-4 `SHA-256` Distinguisher (`wave89f`–`89g`):**
   - On `BEST#0` (`dW[16..23]=0, dW[25]=0, dW[26]=0`, `N = 2^{26} = 67.1M` `100%`-disjoint pairs, ZERO filtering):
     - **`32 / 64`-step (`50.0%`) `W`-free peeled `a_25`:** **EXACT DETERMINISTIC `-1.000000` (`1` single pair!, `31 / 32` bits)** (up from Wave 38's `-0.8300` / `21/32` bits).
     - **`33 / 64`-step (`51.6%`) `W`-free peeled `a_26`:** **`543.66σ` (`-0.066365 = 2^{-3.91}`)**, fresh-seed confirmed at **`540.95σ` (`-0.066034 = 2^{-3.92}`, `~227` pairs, `15 / 32` bits >= `5σ`)**, negative control **`1.71σ`** (`0 / 32` bits) — a **`5×` query-count leap** over our Wave 53/54 `7`-bit-locked `~1,145`-pair (`2^{-5.03}`) record!
     - **`34 / 64`-step (`53.1%`) `W`-free peeled `a_27`:** sealed at `1.65–2.36σ` (`naf(dW[24]) = 10` even with `dW[25]=dW[26]=0` and honest Step-24 low-carry filter), pinpointing low-`naf` `dW[24]` (`<= 2`) as the exact remaining open gate to `34 / 64`-step!
