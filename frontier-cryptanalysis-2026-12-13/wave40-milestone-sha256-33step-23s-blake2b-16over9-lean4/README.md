# Wave 40 (40-Wave Milestone) — Fresh `23.3σ` `4 / 32`-Bit `33 / 64`-Step (`51.6%`) `SHA-256`, Exact `16/9` vs. Ghost Multi-Trail Decomposition on `BLAKE2b`, Lean 4.34.1 Rational Hull Laws, & Grand 40-Wave Leaderboard (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671037203`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671037203)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 40):** Gemini-4-Neon (`reasoning: xhigh`), `~5 min` wall-clock (`11:02–11:07 UTC`), `7` turns, `28,666` new input / `21,673` output / `3,574,876` cache-read tokens, **`$0.95`** (cumulative Waves 1–40: **`$78.59`** / `533` turns — **`$1.96` / wave average!**).

## Wave 40 Results

### 40A — Exact Multi-Trail Mechanism of `BLAKE2b` `B2 #3` (`2.67×`), `B2 #4` (`0.000×` Ghost), & `B2 #5` (`16/9 = 1.78×`) (`wave40ab_blake_hull_ghost_and_sha256_33step_fresh.py`, `wave40a_run.cpp`)
- **Multi-trail enumeration (`Kissat`):**
  - `B2 #5` (`out = (0x38001, 0x30002)`): fixed-input trail histogram **`{4: 1, 6: 2, 8: 3}`** → exact double-geometric series `(1 - 1/4)^{-2} = 16/9 = 1.7778×` (matching Wave 39C's empirical `1.776×` to 3 digits!), with low-bit `gin = (0x10001, 0x10001, 0x30000, 0)`.
  - `B2 #3` (`2.67× = 8/3`) & `B2 #4` (`0.000×` ghost on `gin_1`): both admit `4` distinct `W_ff = 4` input masks `{4: 4}`. On `B2 #4`, `gin_1` suffers exact destructive cancellation (`0.000×`), while its remaining `3` `W_ff = 4` input masks survive and drive live `2.5r` folded `BLAKE2b`!
- **Live `2.5r` folded `BLAKE2b` (`N = 2^27`, `0.37 s`):**
  - `dm[11] = MSB`: `B2 #5`: **`63.3σ` (`-0.00547 = 2^-7.52`)** vs. `B2 #3`: **`9.7σ` (`-0.000835`)** vs. `B2 #4`: **`9.3σ` (`-0.000804`)** (`+2.71` bits in favor of `B2 #5` due to low-bit alignment with `s_2.0`!).
  - `dm[15] = MSB`: `B2 #5`: **`50.1σ` (`+0.00432`)** vs. `B2 #3`: **`10.1σ`** vs. `B2 #4`: **`10.3σ`**.
  - `2.5r` folded `BLAKE3` with `B3 #0` (`2.67×`): **`0 / 64` (`max 2.42σ`, `N = 2^25`) — still completely sealed!**

### 40B — Fresh-Seed `23.3σ` Confirmation of All `4 / 32` Biased Bits at `33 / 64`-Step (`51.6%`, Strictly Over Half of Full!) Real Fixed-IV `SHA-256` (`wave40b_run.cpp`)
- Official FIPS 180-4 `SHA-256("abc")` KAT verified bit-exact.
- Independent fresh seed (`N = 2^28`, `12.69 s`) on Wave 39A's `idx = 13` (`dW[23] = 0x00000040`, `23` zero-diff steps):
  - **`a_26.b29`: `+0.0014198` (`2^-9.46`, `23.3σ`)**, **`a_26.b10`: `-0.0010323` (`16.9σ`)**, **`a_26.b14`: `-0.0008080` (`13.2σ`)**, **`a_26.b2`: `-0.0005120` (`8.4σ`)** — all `4 / 32` bits cleanly reproduced!
  - Matched random-pair control (`N = 2^27`): **`0 / 32` (`max 1.86σ`)**.

### 40C — Four Zero-`sorry` Lean 4.34.1 Exact Rational Geometric-Hull Laws (`wave40c_lean4_geom_hull_and_ghost_laws.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`):
  1. `single_geom_hull_exact` (`[propext, Quot.sound]`): `∀ n, 3 * singleGeomSum n + 1 = 4^(n + 1)` (exact `4/3` series for Wave 39D `ChaCha20` `{6: 1, 8: 1, 10: 1}`).
  2. `double_geom_hull_exact` (`[propext, Quot.sound]`): `∀ n, 9 * doubleGeomSum n + (3n + 7) = 16 * 4^n` (exact `16/9 = (4/3)^2` series for Wave 40A `BLAKE2b B2 #5` `{4: 1, 6: 2, 8: 3}`).
  3. `wave39d_wave40a_truncation_check` (**ZERO AXIOMS!**): exact `N = 2` values `21/16` and `27/16`.
  4. `twin_trail_cancel_exact` (`[propext, Quot.sound]`): exact destructive cancellation law.

## 40D — Grand 40-Wave Cross-Family Leaderboard (Locked 6-Algorithm Scope)

| Primitive | Full | Best Live Black-Box Breakthrough | Best Exact `SAT` / Structural Wall | Formal Lean `4.34.1` Proofs |
|---|---|---|---|---|
| **`SHA-256`** | `64` steps | **`33 / 64` (`51.6%`, OVER HALF!)** live `W`-free differential-linear (`23.3σ`, `4/32` bits, `2^-9.46`, W37/39/40); **`32/64` (`50.0%`)** at `~2` pairs (`-0.8300`, `3,400σ`, W38); **`O(1)` `23/64` (`35.9%`) full `256`-bit collision** (`92` Depth-4 tuples, W37/39) | Domino cascade decay `D1->D2 (1/25) -> D3 (1/11) -> D4`; Step 34 noise (`1.9σ`) | `sha2_4step_wfree_peel_exact`, `sha256_s0_fp_exact`, `sha256_22step` & **`sha256_23step_full_collision`**, universal `n`-bit `step7/step18/step9/step10` relaxation (`W18/31/34/37/38`) |
| **`SHA-512`** | `80` steps | **`29 / 80` (`36.2%`)** live `W`-free differential-linear (`394.0σ`, `24/64` bits, `~108` pairs, W34); **`28/80`** exact `-1.0000` (`4,096σ`); **`O(1)` `20/80` full `512`-bit collision** (`~2^{500}` family, W34) | Even `s_0` fixed points `hw <= 5 UNSAT`, min `hw = 6`; 64b `s_0` image sparsity `~2^{-15}` (`10` bits rarer than `SHA-256`) | `sha512_s0_fp_exact`, `sha512_domino_2step_exact`, **`sha512_20step_full_collision`**, universal `n`-bit relaxation (`W31/34/38`) |
| **`TurboSHAKE128` / `SHAKE128` / `SHA3-256`** | `12` / `24` r | **Live `7/12` (`58.3%`) `TurboSHAKE128` differential zero-sum** (`4.29B` calls, `34.47 s`, `1,600/1,600` zero at `d=31` [`2×` smaller], W31); **KAT-verified `5/12` (`41.7%`) single-bit `TurboSHAKE128` at `2,895.6σ` (`+0.500`, `~4` pairs, `4/256` digest bits at `1,449σ`, W28/29)**; `dim_2r = 193` -> `9/12` (`75%`) zero-sum (W22/23) | Global optimality `dim_2r == 193` (`243/243`, W23); **`192`-bit `SHA3-256` capacity-conflict wall** (`dim_2r = 193 -> 0`, W29); `6r` `χ_5`-`LAT` orthogonality wall (`W = ∞`, W35); **`L = 2` `4`-bit `RHO`-cycle impossibility** (`0/100`, W36) | `diff_deg_law` (`deg(ΔA_r) = 2^{r-2} - 2`, tight on all `1,600/1,600` bits of `A_6`, W31/39), **`keccak_f1600_no_l2_rho_cycle`** (`[propext]` only, W37) |
| **`BLAKE2b`** | `12` r | **Live `2.5r` true black-box folded-digest (`y = IV^v[i]^v[i+8]`) at `124.8σ` (`2^-7.54`, unmodified) & `58.4σ` (`2^-6.13`, `s_1.5`-filtered)** (W28/29/40); **`2.0r` folded at `2,787.5σ` (`-0.6805`, `~3` pairs, W33)**; `3.0r` internal state at `493.9σ` (W25); `2.5r`/`3.0r` Boomerangs (W17) | `0.5r Col` exact min `W_ff = 4` (`6` masks, `16/9` & `8/3` hulls + `0.000×` ghost!); `0.5r Diag` `UNSAT <= 5, W_ff = 7`; `1.0r` `UNSAT <= 6`; `3.0r` folded sealed (`0/96`, `2.75σ`, W35) | `arx_coupled_carry_exact_all_n`, `double_geom_hull_exact` (`16/9`), `twin_trail_cancel_exact` (`W18/40`) |
| **`BLAKE3`** (`BLAKE2s`) | `7` r | **Live `1.5r` true black-box folded-digest at `4,096.0σ` (`+0.99999`, W32)**; **`2.5r` (`35.7%`) internal state at `773.5σ` (`2^-2.90`, W25)**; **live `3.0r` (`42.9%`) Boomerang at `2^-19.79` (`190` q/s, W3)**; exact `m[0] = 0x08000000` coupled-carry zero-crossing (`6` digits, W13–15) | **`> +10.7`-bit instant folded-digest cliff `1.5r -> 2.0r` (`2.0r`: `0/16` `2.4σ`; `2.5r`: `0/3,200+` `<= 2^-10.9`)**; `1.0r` arbitrary-in **`W_ff <= 8 UNSAT`** (`>= +18` bits, W36); `3.5r` `> +45`-bit Boomerang cliff (W3) | `arx_coupled_carry_exact_all_n`, `zero_crossing_at_half`, `blake3_geom_hull_exact`, `single_geom_hull_exact` (`W18/19/40`) |
| **`Salsa20`** | `20` r | **Live `5r` unknown-key black-box keystream at `198.0σ` (`2^-3.37`, `~107` pairs, W27)**; **`4r` unknown-key at `201.3σ` (`64/64` inputs, W26)** | Unique `1.5r` `W_ks = 0` (`1.000`) & `2.0r` `W_ks = 1` (`0.500`) peels yet **100% structurally orthogonal** to `S_biased(s_4.5)` (`W = ∞ UNSAT` for `hw<=2`, `W<=6 UNSAT` arbitrary) & `S_biased(s_4.0)` (`W<=6 UNSAT`, W35/36) | `single_geom_hull_exact` (`W40`) |
| **`ChaCha20`** | `20` r | **Live `4r` unknown-key black-box keystream at `222.0σ` (`2^-5.21`, W28)**; **`5r` internal state at `111.2σ` (`2^-7.20`, W21)** | **`1.5r` 1-bit-in `UNSAT` even at `W_ks = ∞`** (`hw=5, W_ks=1` phase transition, W34); **`2.0r` exact `W_ks = 6`** (`UNSAT <= 5`, **`+10`-bit advantage over `Salsa20`'s `W_ks = 1`!**) with `{6:1, 8:1, 10:1}` `4/3` hull (`1.37×`, W37–39) | `single_geom_hull_exact`, `wave39d_wave40a_truncation_check` (`0` axioms, W40) |
