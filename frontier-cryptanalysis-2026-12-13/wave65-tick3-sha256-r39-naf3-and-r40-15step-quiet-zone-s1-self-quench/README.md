# Wave 65 — TICK 3 (Pure Offense: `SHA256-r39` & `SHA256-r40` Collision Resistance): Concrete `NAF = 3` (`20/23` Zero Expanded Words!) `SHA256-r39` Schedule, Theoretical-Maximum `15`-Step Quiet Zone (`ΔW[17..31] == 0`), & Discovery of the Self-Quenching `σ_1` Signed-Modular Cycle (`1 → 2 → 1 → 1`) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7676776531`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7676776531)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 65 TICK 3):** Gemini-4-Neon (`reasoning: xhigh`), `~10 min` compute (`17:20–17:39 UTC` incl. pause/diagnostics), `16` turns, `50,605` new input / `28,728` output / `7,529,286` cache-read tokens, **`$1.71`** (cumulative Waves 1–65: **`$146.18`** / `935` turns).

## Offensive Discoveries (`SHA256-r39` & `SHA256-r40` Exact Concrete-Pair Signed-Modular Search)

1. **Exact Concrete-Pair NAF SAT Encoder (`W' + N == W + P mod 2^{32}`, `wave65a_SHA256_R39_R40_SIGNED_MODULAR_OFFENSE.py`):**
   - Encodes TWO real 32-bit FIPS 180-4 `SHA-256` message schedules `(W, W')` with exact ripple-carry adders (`4 / 4` NAF causal checks PASS: `0xffffffff = 1`, `0x0003ffff = 2`, `0x80000000 = 1`, `0x7 = 2`; zero differential-approximation ghosts!).

2. **`SHA256-r39` (`q = 13`) Exact Cancellation Mechanism & Concrete `NAF_tail = 3` Pair (`wave65a`, `wave65b`, `wave65c`):**
   - At `q = 13` (`ΔW[s..s+12] == 0`), step `t = s + 15` has `t - 16 = s - 1` (still `1` step OUTSIDE the quiet zone!), allowing `δW[s - 1] = -δσ_1(W[s + 13])` to **cancel `σ_1(W[s + 13])` completely**, yielding **`6` FREE EXTRA ZEROS** `ΔW[s+14 .. s+19] == 0`!
   - **Concrete `w65a_r39_s16_t3` pair (`1.19 s`, independently re-expanded bit-exact in pure Python):**
     - **`20 / 23` expanded words `W[16..38]` IDENTICALLY ZERO**, with **ONLY `3` SIGNED BITS TOTAL** (`NAF_tail = 3`):
       - `ΔW[16..28] == 0` (`13` zeros)
       - `δW[29] = -8` (`0xfffffff8`, `NAF = 1`)
       - `ΔW[30..35] == 0` (`6` more zeros!)
       - `δW[36] = -8` (`0xfffffff8`, `NAF = 1`)
       - `ΔW[37] == 0`
       - `δW[38] = +2^{16}` (`0x00010000`, `NAF = 1`, via `8 >> 10 == 0` shift-off + carry cancellation!)
   - Also found concrete `s = 12` (`NAF_tail = 9`), `s = 13` (`NAF_tail = 7`), `s = 14` (`NAF_tail = 8`), `s = 15` (`NAF_tail = 5`).

3. **`SHA256-r40` (`q = 14` → Theoretical-Maximum `15`-Step Quiet Zone!) & The Self-Quenching `σ_1` Signed-Modular Cycle (`1 → 2 → 1 → 1`):**
   - At `q = 14` (`ΔW[s..s+13] == 0`), step `t = s + 16` has `t - 16 = s` (now INSIDE the quiet zone, `δW[s] == 0`), forcing `δW[s+16] = δσ_1(W[s+14]) != 0` — explaining in one equation why `r40` (`q = 14`) explodes across `s = 12..17` (`r40_s17_t5: UNSAT` in `27.83 s`).
   - **YET AT `s = 17..18`, `Kissat` DISCOVERED A SELF-QUENCHING `σ_1` SIGNED-MODULAR CYCLE INSIDE REAL FIPS 180-4 `SHA-256` (`w65a_r40_s18_t6`, `18.30 s`):**
     - Achieves the **THEORETICAL MAXIMUM `15`-STEP CONSECUTIVE QUIET ZONE `ΔW[17..31] == 0`** (`16` zeros forces `W == W'`!) AND keeps `NAF_tail = 6` across all `8` remaining steps `t = 32..39`:
       - `δW[32] = -2^{15}` (`NAF = 1`) → `δW[34] = -2^{28} - 2^5` (`NAF = 2`) → **`δW[36] = -4` (`NAF = 1`, `σ_1` *contracts* `2` bits back to `1` bit!!)** → **`δW[38] = +2^{15}` (`NAF = 1`, *contracts* back to `1` bit!!)**, plus `δW[39] = -2^{15}` (`NAF = 1`)!
     - Also found `15`-zero `r40_q15_s16_t9` (`ΔW[16..30] == 0`, `NAF_tail = 9`) and `r40_q15_s17_t8` (`ΔW[17..31] == 0`, `NAF_tail = 8`: `+2 -> +2^{14} -> NAF=2 -> NAF=3 -> +2`)!
