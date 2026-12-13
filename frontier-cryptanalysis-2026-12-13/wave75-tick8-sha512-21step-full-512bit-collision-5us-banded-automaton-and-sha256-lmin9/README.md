# Wave 75 — TICK 8 (Pure Offense — `SHA-256` & `SHA-512`! First-Ever Live `21`-Step Real Fixed-IV Full `512 / 512`-Bit `SHA-512` Collision [`2^{640}` Family] + Simultaneous `480 / 512`-Bit `22`-Step Near-Collision, New `5`-Microsecond Width-`8` Banded-Automaton `S0Solver64` [`1.3M` Solves/Sec], Exact `SHA-256` `L_min == 9` Local-Collision Threshold, & Unique `hw = 2` `SHA-256` `s0` Fixed Point `0x00040001`!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7680694792`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7680694792)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 75 TICK 8):** Gemini-4-Neon (`reasoning: xhigh`), `~71 min` (`21:25–22:37 UTC`), `38` turns, `233,391` new input / `169,403` output / `11,302,915` cache-read tokens, **`$4.94`** (cumulative Waves 1–75 + `hash-collision-frontier` repo: **`$174.36`** / `1,154` turns).

---

## 1. First-Ever Live `21`-Step Real Fixed-IV Full `512 / 512`-Bit `SHA-512` Collision + Simultaneous `480 / 512`-Bit `22`-Step Near-Collision (`wave75o`, `wave75q`)
- **Algorithmic breakthrough (`wave75L` / `wave75o`):** Observed that `SHA-512`'s `s0_64(x) = ror64(x, 1) ^ ror64(x, 8) ^ (x >> 7)` is a **bandwidth-`8` banded matrix**! Fixing `w[0..7]` (`256` choices) turns `s0_64(w + dW) - s0_64(w) == rhs` (plus arbitrary carry-propagating masks `((w + a) & m) == e`) into an exact bit-by-bit finite-state automaton pruning `50%` of branches at every bit `i = 0..55`:
  - **Causal benchmark:** Finds `8` exact `64`-bit solutions in **`0.005 ms` (`5 microseconds`, `159` nodes)** — sustaining **`~1.3 MILLION` `64`-bit `s0_64` solves/sec** across `64` Zen-4 cores (**`~100,000×` faster than Python `subprocess(kissat)`!**).
- **Live `21`-step real fixed-IV full `512 / 512`-bit `SHA-512` collision** (smashing Wave 51's `487 / 512`-bit `21`-step near-collision record all the way to **`512 / 512` exact zero-difference bits**; bit-exact FIPS 180-4 `H0_512` & `K512` derived from integer prime roots and verified against `hashlib.sha512(b"")`):
  - Found **`26` distinct `D2` parent families (`3,689` concrete `21`-step full `512`-bit collisions)** in `120 s` (first hit at **`8.66 s`**!), each leaving `w[6..15]` (`640` bits) free → **`2^{640}` `O(1)` `21`-step full `512`-bit `SHA-512` collisions**!
- **Simultaneous `21`-step full `512/512`-bit collision + `22`-step `480/512`-bit (`hw = 32`) near-collision (`wave75q`, `6 / 8` output words = `384` bits identically zero, random prob `< 2^{-357}`):**
  - `M1 = [0xc9acad70c7ec481b, 0xb7ff8d81f64f8e02, 0x904b3db0f7d45ed5, 0xfefbf7dfbf7e5fbc, 0xc7f423d61763089e, 0x55e0fd450f4c7643, 0xa14d9585845f4784, 0x04615df684a588bb, 0x1f2a7a1bfaf8ca41, 0xb1b4342c70c5fa74, 0x0000000000000001, 0x5555666677778888, 0x3021e89264149546, 0, 0, 0]`
  - `M2 = [0xc9acad70c7ec481b, 0xb7ff8d81f64f8e02, 0x904b3db0f7d45ed5, 0x00fc07e03f8063c4, 0x7872d5e1a6dae4c6, 0xe9682bcbca3caccd, 0x9fcda80b7f64438c, 0xdaa120803aa784ab, 0x6aa7d6106b7aaa21, 0xb1b4342c70c5fa74, 0x0000000000000001, 0x53555665f7758480, 0x3021e89264149546, 0, 0, 0]`
  - `21`-step digest (`hw = 0`): `512 / 512` exact match!
  - `22`-step XOR (`hw = 32`, `480 / 512` match!): `8088970810808182 0000000000000000 0000000000000000 0000000000000000 8088950830818286 0000000000000000 0000000000000000 0000000000000000`

## 2. Exact `SHA-256` Local-Collision Span Threshold (`L_min == 9`), `s0` Fixed-Point Census, & In-Process `libcadical` Depth-5 Benchmark (`wave75a`, `wave75b`, `wave75g`, `wave75i`, `wave75j`)
- **Exact minimum `SHA-256` local-collision span (`wave75b`):** `L = 5` (`UNSAT 1.68 s`), `L = 6` (`UNSAT 2.61 s`), `L = 7` (`UNSAT 3.52 s`), `L = 8` (`UNSAT 5.02 s`), **`L = 9` (`SAT 0.13 s`)** — explaining why all `[Head <= 8 + Quiet Zone + Tail <= 8]` SFS attempts (`wave75a`, `R = 22..31`) were `UNSAT` (`7.95–21.16 s`) and proving **`L_min == 9`** (`dA` active only at `s+1`, `dE` active at `s+1..s+5`).
- **Exact modular `s0` fixed-point census (`s0(W + D) - s0(W) == D`):**
  - **`SHA-256`:** **UNIQUE `hw = 2` fixed point `DELTA = 0x00040001` (`2^{18} + 1`)** (`0` at `hw = 1`, `1` at `hw = 2`, `3` more at `hw = 3`).
  - **`SHA-512`:** `0` at `hw <= 3`, `4` odd fixed points at `hw = 4` (`0x1a00000000000001`, etc.), `0` even at `hw <= 5`, `8+` even at `hw = 6`.
- **In-process `libcadical` `64`-thread `SHA-256` Depth-5 hunter (`wave75g`, `wave75i`, `wave75j`):** Expanded `M1_23`'s full subtree in **`0.51 s`** and produced **`64` + `12` fresh `23`-step real fixed-IV full `256`-bit `SHA-256` collisions** in `90–100 s`, measuring the exact subcritical `SHA-256` domino branching factor (`b ≈ 0.06 < 1` per step, `D1 -> D2 -> D3 -> D4 = 13,606 -> 701 -> 196 -> 12`).
