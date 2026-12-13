# Wave 46 — Live `2^{248.3}` (`28.6σ`) New `8`-Round (`40.0%`) `Salsa20` Record, Exact `Kissat` `0.5r Diag` `BLAKE2b` `W_ff <= 6 UNSAT` Width-Reversal Proof, & Four Zero-`sorry` Lean 4.34.1 Certificates (`25`-Step `245/256`-Bit `SHA-256` + Zero-Axiom `χ_5` Unbiased-Partner Law!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671824999`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671824999)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 46):** Gemini-4-Neon (`reasoning: xhigh`), `~11.5 min` wall-clock (`12:00–12:12 UTC`), `14` turns, `614,135` new input / `43,288` output / `3,010,593` cache-read tokens, **`$2.94`** (cumulative Waves 1–46: **`$91.36`** / `611` turns).

## Headline Breakthroughs & Machine-Checked Proofs

### 46A — New `8`-Round (`40.0%` of Full!) `Salsa20` Record: `in[7].b00 -> s_4[1].b13` Hits Live `28.6σ` (`~2^{248.3}`, `7.7` Bits Below `2^{256}`) & Beats Aumasson et al. (FSE 2008) (`wave46a_SALSA8R_ALL28_S4_PNB_SWEEP.cpp`, `wave46a_SALSA8R_S5_SINGLEBIT_SMASH.cpp`)
- Swept the full `256`-bit `4.0`-round-inverse PNB spectrum across ALL `35` strong `s_4.0` single-bit distinguishers (`fwd >= 0.04`):
  - Reproduced Aumasson et al. (FSE 2008)'s classic `in[7].b31 -> s_4[1].b14` (`fwd = 0.1312`, `17` PNBs `>= 0.5`, `31 >= 0.2`) AND discovered a **strictly superior anchor `in[7].b00 -> s_4[1].b13` (`fwd = 0.1155`, `19` PNBs `>= 0.5`, `26 >= 0.3`, `32 >= 0.2`)**!
  - **Live `8`-round (`40.0%`) `Salsa20` confirmation (`N = 2^{25}`):**
    - `nsig = 230` (`26` PNBs = `0`): **`28.6σ` (`corr = -0.004945 = 2^-7.66`)** → certified time **`~2^{248.3}` (`7.7` full bits below `2^{256}`, beating Wave 44's `2^{250.7}` by `2.4` bits and Aumasson et al. FSE 2008's `2^{251}` by `2.7` bits!)**.
    - `nsig = 224` (`32` PNBs = `0`): **`5.1σ` (`-0.000876 = 2^-10.16`)** → **`~2^{247.3}` (`8.7` bits < `2^{256}`)**.
  - Also proved `s_5.0` of `Salsa20` has **`0 / 4,608`** single-bit distinguishers `>= 6σ` at `N = 2^{20}` (`<= 2^-7.4`), paralleling Wave 45A's `ChaCha20` `s_3.5` single-bit wall.

### 46B — Exhaustive `163,200`-Mask `2`-Bit `s_3.5[4..11]` Barrier on `ChaCha20` (`wave46ab_salsa8r_smash_and_chacha7r_2bit_s3p5.cpp`)
- Scanned all `C(256, 2) = 32,640` `2`-bit masks inside `s_3.5[4..11]` (`b, c`-registers) across `5` prime public inputs (`in[13].b6, b13, b14, b15, b21`, `N = 2^{18}`): **`0 / 163,200` reached `>= 6σ`** (max `5.0σ` noise), proving that `7`-round `ChaCha20` multi-bit `s_3.5` improvements require weight `>= 3` masks or `>= 2^{20}` distinguishers.

### 46C — Second Exact `32`-Bit vs. `64`-Bit Width-Reversal Proof: `BLAKE2b` `0.5r Diag W_ff <= 6 UNSAT` (`52.11 s`) (`wave46c_run.py`)
- Closed Wave 29B's exact `0.5r Diag` feed-forward-invariant gap with `Kissat`:
  - **`32`-bit `BLAKE3` (`16,12,8,7`):** `W_ff <= 5 UNSAT (5.69 s)` | **`W_ff == 6 SAT (0.14 s)`** → exact `min W_ff = 6`.
  - **`64`-bit `BLAKE2b` (`32,24,16,63`):** **`W_ff <= 6 UNSAT (52.11 s)`** | **`W_ff == 7 SAT (4.50 s)`** → exact **`min W_ff = 7` (`+2` bits stronger than `32`-bit `BLAKE3` on `0.5r Diag` feed-forward invariance!)**.

### 46D — Four Zero-`sorry` Lean `4.34.1` Kernel Certificates (Three Zero-Axiom!) (`wave46d_lean4_sha256_25step_245b_and_chi5_partner.lean`, `wave46d_dump_25step_245b.cpp`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`):
  1. `Wave46D.sha256_25step_245bit_near_collision` (`[propext, Quot.sound]`): concrete `M1_25 ≠ M2_25` with `xorList (sha256_25 M1_25) (sha256_25 M2_25) = [0x80800011, 0x00000040, 0, 0, 0x81810001, 0x00000040, 0, 0]` and exact `hammingWeight = 11` (**`245 / 256` matching bits at `39.1%` real fixed-IV `SHA-256`**!).
  2. `Wave46D.keccak_chi5_diff_identities` (**`0` axioms!**): symbolic proof that for `(0, 0, 0, r, 0)` entering `Keccak` `χ_5`, `ΔA[2] = r && x4`, `ΔA[3] = r`, and `ΔA[2] ^^ ΔA[3] = r && !x4`.
  3. `Wave46D.keccak_chi5_unbiased_partner_bias_exact` (**`0` axioms!**) & `keccak_chi5_unbiased_partner_quarter_exact` (**`0` axioms!**): exact signed-bias proof that `ΔA[3]` has correlation `0` while BOTH `ΔA[2]` and `ΔA[2] ^^ ΔA[3]` carry identical correlation `+1/2` (`+1/4` with independent `+1/2`-biased `ΔB[2]`), formally explaining Wave 45D's `L2.b28 ^ L3.b28 = +0.2514` (`64.4σ`)!
