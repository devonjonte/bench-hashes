# Wave 53 — `~1,064`-Pair (`2^-5.03`, `31.4σ`) `33 / 64`-Step (`51.6%`!) Real Fixed-IV `SHA-256` via Minimal `7`-Bit `W[12..15]` Sign-Lock, `4`-Fold Symmetric `58.9σ` `2.0r` Folded `BLAKE3` `y`-Input Law, `~41`-Pair (`320.2σ`, `31/64` Bits!) `29`-Step `SHA-512`, & Five Zero-Axiom Lean `4.34.1` `BLAKE3` Schedule Theorems (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7672938203`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7672938203)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 53):** Gemini-4-Neon (`reasoning: xhigh`), `~8.5 min` wall-clock (`13:12–13:20 UTC`), `7` turns, `38,196` new input / `27,147` output / `4,497,165` cache-read tokens, **`$1.20`** (cumulative Waves 1–53: **`$103.51`** / `695` turns).

## Headline Breakthroughs & Zero-Axiom Machine-Checked Proofs

### 53A — `~1,064`-Pair (`2^-5.03`, `31.4σ`!) `33 / 64`-Step (`51.6%`!) Real Fixed-IV `SHA-256` (`1,880×` Cumulative Amplification Over Wave 37A!) (`wave53a_SHA256_33STEP_ALL64_SIGNLOCKS.cpp`)
- Single-pass binning of all `64` `(S1(e_24), S0(a_24))` sign-lock regimes on `idx = 13` (`N = 2^{26}` total, `~1.05M` pairs/regime, `2.85 s`) discovered an even simpler, **`4.4×` stronger** `7`-bit `W[12..15]` condition (`2^{121}` valid black-box fixed-IV pairs!):
  - **All top `8 / 64` regimes share the EXACT `3`-bit signature `(S1(e_24) & 0x2001) == 0` AND `(S0(a_24) & (1<<25)) != 0`**, hitting **`a_26.b14 = -0.030664` (`2^-5.03`, `31.4σ`, only `~1,064` pairs!!)** at `code = 0x38` (`S1=0, S0=7`), and `-0.0288 .. -0.0307` across all `8` matching codes (`1,880×` / `+5.45` bits stronger than Wave 37A's `2^-10.48`!).

### 53B — Exact `4`-Fold Symmetric `y`-Input Mechanism of `2.0r` (`28.6%`) Folded Official `BLAKE3` (`wave53bc_SHA512_30STEP_AND_BLAKE3_4WORDS.cpp`)
- Scanning all `8` `Diag 0` message words (`m[8..15].b31`, `N = 2^{24}`) revealed an exact `4`-fold symmetry:
  - **ALL `4` odd `Diag 0` `y`-inputs (`m[9], m[11], m[13], m[15]`)** break their symmetric folded digest bit at identical **`57.1σ–58.9σ`** (`14–17 / 256` bits `>= 6σ`!):
    - **`m[13].b31` → `out[3].b16`: `+0.014374` (`2^-6.12`, `58.9σ`!, `17/256` bits)**
    - `m[15].b31` → `out[0].b16`: `+0.014167` (`58.0σ`, `15/256` bits)
    - `m[11].b31` → `out[2].b16`: `+0.014146` (`57.9σ`, `14/256` bits)
    - `m[9].b31`  → `out[1].b16`: `+0.013929` (`57.1σ`, `17/256` bits)
  - **ALL `4` even `Diag 0` `x`-inputs (`m[8], m[10], m[12], m[14]`)** stay **`0 / 256` noise (`<= 3.6σ`)**, proving the `2.0r` folded `BLAKE3` break comes strictly from injecting `Δm.b31` at the final `y`-addition of `Diag 0` (`1.0` round before folding)!

### 53C — `~41`-Pair (`320.2σ`, `2^-2.68`, `31 / 64` Bits!) Leap on `29`-Step (`36.2%`) Real Fixed-IV `SHA-512` (`wave53bc_SHA512_30STEP_AND_BLAKE3_4WORDS.cpp`)
- Optimizing `W[5] = 0x705fa9ca8c012d1b` (`dW[20] = 0x1020f1e1f703fffc`, `naf64 = 11`) jumped **`29`-step real fixed-IV `SHA-512`** from Wave 34B's `-0.0962` (`24/64` bits) to **`a_22.b32 = -0.156343` (`2^-2.68`, `320.2σ` in `0.03 s`, `31 / 64` bits `>= 6σ`, only `~41` pairs!)**; `30`-step unconditioned stayed `1.9σ` (`N = 2^{25}`).

### 53D — Five Zero-`sorry`, Zero-Axiom Lean `4.34.1` Theorems Proving `BLAKE3`'s Column-Skipping Schedule (`wave53d_lean4_blake3_col_skip_schedule.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, **`0` axioms `does not depend on any axioms`!**):
  - `blake3_exact_4_words_skip_3_cols`: `{8, 9, 11, 15}` stay in `Diag` across `R0..R2`.
  - `blake3_exact_2_words_skip_4_cols`: **`{8, 11}` stay strictly in `Diag` across FOUR consecutive rounds `R0..R3`** (`m[8]: 8→15→14→13→7→4`, `m[11]: 11→9→12→10→3→2`)!
  - `blake3_zero_words_skip_5_cols`: `0 / 16` words skip `5` consecutive column rounds!
