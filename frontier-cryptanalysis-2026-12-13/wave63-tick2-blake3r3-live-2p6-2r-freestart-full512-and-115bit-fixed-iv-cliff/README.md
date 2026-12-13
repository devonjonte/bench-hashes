# Wave 63 — TICK #2 (Pure Offense: `BLAKE3-r3` Collision Resistance): Live `1.000` (`1.5r`) and `2^{-6.004}` (`2.0r`) Free-Start Full `512`-Bit `BLAKE3` Collisions via `{m[3], m[7], m[10], m[13]}` Zero-`R2` Backdoor, Exact `W = 5` Real-Fixed-IV `1.5r` Tail, & `+115`-Bit Free-Start vs. Real-Fixed-IV Phase-Transition Cliff (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7676579071`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7676579071)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 63 TICK #2):** Gemini-4-Neon (`reasoning: xhigh`), `~8.5 min` wall-clock (`17:07–17:15 UTC`), `8` turns, `42,853` new input / `31,674` output / `4,059,190` cache-read tokens, **`$1.21`** (cumulative Waves 1–63: **`$143.69`** / `914` turns).

## Offensive Discoveries (`BLAKE3-r3` Collision Resistance)

1. **The `{m[3], m[7], m[10], m[13]}` Zero-`R2`-Cost (`W(R2) == 0`) Diagonal-Skipping Backdoor (`wave63a`, `wave63c`):**
   - Under `BLAKE3`'s `SIGMA` permutation, `{m[3], m[7], m[10], m[13]}` occupy ALL FOUR `mx` (first-addition) slots of `R2_Col`, NEVER appear in `R1_Diag` or `R2_Diag` (and `{m[3], m[7]}` also skip `R0_Diag`!).
   - **LIVE Verified on Official KAT-Checked `BLAKE3` (`out[0] = 0xb94913af`, `wave63c_LIVE_2R_FREESTART_BLAKE3_W6_FULL512_COLLISION.cpp`):**
     - **`1.5`-round (`R1_Diag + R2_Col + R2_Diag`) free-start FULL `512`-bit state collision (`Δm[13] = 0x80000000`):** **`100,000 / 100,000` = exact probability `1.000000` (`W == 0`)**!
     - **`2.0`-round (`R1 + R2`, two full rounds!) free-start FULL `512`-bit state collision (`Δm[13] = 0x80000000`):** **`16,335 / 2^{20}` = `2^{-6.004}` (exact theory `2^{-6.000}`, `W == 6`)**, yielding concrete colliding `256`-bit folded digests (e.g., `a17a8af2 19fe9106 ec314699 805ca72a 65cda023 b6c4e0c6 f3618a74 d1dce63f`)!

2. **Real Fixed-IV `BLAKE3-r3` (`Δv_0 == 0`) Exact `1.5`-Round Tail Minimum (`wave63b`, `wave63d`):**
   - With `Δm = {3, 4, 6, 7} = 0x80000000`, found a real-fixed-IV-compatible `3`-round trail whose entire final `1.5` rounds (`R1_Diag + R2`) cost **`W(R1_Diag + R2) == 5`** (`per_HR = [176, 515, 318, 5, 0, 0]`, `1 / 32` probability!) — AND proved `W = 5` is the **exact global minimum** across all `65,535` 16-word MSB message patterns (`msb_16w_cfh3_w4: UNSAT` in `0.73 s`)!

3. **Shocking `+115`-Bit Free-Start vs. Real-Fixed-IV Phase-Transition Cliff Exposed for Wave 64 (TOCK #2!):**
   - **Weight-Independent (`W = ∞`) Real-Fixed-IV Impossibility (`0.01 s`, `drat-trim s VERIFIED`!):** On `{m[10], m[13]}` (which yield `W(R1+R2) = 6` on free-start!), enforcing real fixed IV (`Δv_0 == 0` through `R0`) makes `Δv_{2.5} == 0` **`UNSAT` even at `W = ∞` (`0.01 s`, `drat-trim s VERIFIED`!)** because `R0_Diag` zeros `8` words of `Δv_1` (`G_0, G_3`), bijectively colliding with `R2_Col`!
   - **Across ALL `255` MSB patterns of `R2_Col` (`{2,3,4,7,10,12,13,14}`):** Even when giving Round `0` **infinite free weight (`W(R0) = 0`)**, requiring real fixed-IV reachability through `R0` jumps `W(R1 + R2)` from **`6`** (free-start) to **`> 120`** (`msb_r2c_cfh2_w120: UNSAT` in `2.88 s`, `msb_r2c_full_w120: UNSAT` in `1.35 s`)!
