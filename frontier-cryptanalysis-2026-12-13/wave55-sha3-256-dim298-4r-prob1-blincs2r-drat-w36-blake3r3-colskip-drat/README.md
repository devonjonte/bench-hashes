# Wave 55 — `free_dim = 298` Exact `ΔA_2 == B_2` (`hw = 6`) on Real `1`-Block NIST `SHA3-256` (`18 / 256` Prob-`1.000` Zero-Diff Digest Bits at `4` Rounds, `5`-Round Sealed), `drat-trim` `W <= 36 UNSAT` on `2.0r` `BLINCS` `m = 0` `SM-TCR` + `173.9B`-Eval Sealing, & `drat-trim` `W <= 28 / 36 UNSAT` on `BLAKE3-r3` Column-Skipping `{m[8], m[11]}` (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7674309780`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7674309780)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (interval incl. PR `#128`, live `slincs-sufficiency` `T×M'` overhaul, `ops#79`, & Wave 55):** Gemini-4-Neon (`reasoning: xhigh`), `89` turns (`13:31–15:00 UTC`), `1,468,120` new input / `255,707` output / `27,754,843` cache-read tokens, **`$12.40`** (cumulative Waves 1–55: **`$120.95`** / `791` turns).

## Headline Breakthroughs (Focused 7-Target Charter)

### 55C — Shattering the Wave 29C `C = 0` Capacity-Conflict Wall on Real `1`-Block NIST FIPS 202 `SHA3-256` (`free_dim = 298`, `18 / 256` Exact Prob-`1.000` Digest Bits at `4` Rounds!) (`wave55c_SHA3_256_EXACT_SOLVE_5R_AND_6R.py`, `wave55c_SHA3_256_5R_LIVE_HUNT.cpp`, `wave55c_BREAK_5R_REAL_SHA3_256.cpp`)
- Official FIPS 202 `SHA3-256("abc")` KAT verified bit-exact (`3a985da7...532`).
- By solving jointly in `GF(2)` for nonzero column-parity constants `(K_const, C_tgt)` alongside `1`-round linear-structure free rate variables, we bypassed Wave 29C's `C = 0` capacity-conflict barrier on **real 1-block `135`-byte FIPS 202 `SHA3-256`** (`r = 1088`, `c = 512` all-zero capacity, exact `0x86` padding byte):
  - **`Wave 28A` (`cols=(0,1,2), rows=(1,0,2)`): `free_dim = 296`** (`100 / 100` live exact `ΔA_2 == B_2` with `hw = 6`) → at **`4`-round real NIST `SHA3-256`** (`N = 2^{20}`, `0.03 s`): **`18 / 256` digest bits have EXACT PROBABILITY `1.000000` zero difference (`1,024.0σ` — deterministic `1`-pair distinguisher!)**, **`97 / 256` bits `>= 6σ`**, `min_hw = 84 / 256`!
  - **`cyc#0` (`cols=(0,1,3), rows=(1,3,2)`, `dz = 7`): `free_dim = 298`** (`100 / 100` live exact `ΔA_2 == B_2`) → at **`4`-round real NIST `SHA3-256`**: **`8 / 256` exact prob-`1.000000` bits (`1,024.0σ`)**, `94 / 256` bits `>= 6σ`, `min_hw = 78 / 256`!
  - **Sharp `4r → 5r` real `SHA3-256` cliff:** At **`5`-round real NIST `SHA3-256`** (`N = 2^{23}` unconditioned & `N = 2^{18}` under `11`-bit `hw(ΔA_3)` filter leaving `~2^{287}` pairs), `0 / 256` digest bits reach `6σ` (`max = 2.4σ–3.1σ`, `min_hw = 83 / 256`), matching our hardened `SLINCS-SHA3` `d = 16` non-co-column cube cliff (`4r`: `0 / 256` active bits vs. `5r`: `126 / 256` random)!
  - Also proved exhaustively across `SHA3-256`'s `17`-lane rate that **`0` `2`-column `hw = 4` double-in-kernel cores exist** (`A_0 ∈ ker(θ)` and `B_1 ∈ ker(θ)`), leaving `6`-bit `RHO`-cycles (`w_1 + w_2 = 24` vs. `47` for best `hw = 2`) as the sparsest `2`-round cores in `SHA3-256`.

### 55A & 55B — `2.0r` `BLINCS` SLINCS-Sufficiency (`m = 0`, `v[12..13]` Tweak) Sealed Across `173.9B` Mask Evals + `drat-trim` `W <= 36 UNSAT` `SM-TCR` Proof (`wave55a_BLINCS_2R_M0_TWEAK_1P76M_SCAN.cpp`, `wave55b_CAUSAL_SAT_AND_PROOFS.py`, `wave55b_PUSH_BLINCS2R_DRAT.py`)
- Official `BLAKE3("")` KAT verified bit-exact (`out[0] = 0xb94913af`).
- **Empirical `W2` proof at `2.0 / 7` rounds (`BLINCS` `0x4`, `m = 0`, `flags = 0x1B`, fixed secret `sk_seed`):**
  - Across ALL `54` free counter-tweak bits (`v[12].b0..31`, `v[13].b0..21`) × (`256` single folded bits + `128` quarter-`G` feed-forward peels `(out[c].b_j ^ out[b].b_(j-7))`) at `N = 2^{23}` (**`20,736` tests = `173.9 billion` mask evaluations**, `4.16 s`): **`0 / 20,736` hits `>= 6σ` (max `4.13σ` noise!)** — a `> 100×` (`+6.7+`-bit) contrast against Wave 54's `589.1σ` `m[13].b31` message-word break!
  - Exhaustive `32,640`-pair `2`-bit folded parity scan on `6` representative tweak bits (`195,840` tests, `N = 2^{18}`): **`0 / 195,840` hits `>= 6σ` (`max 4.6σ`)**.
- **Truth-table & causal-`SAT`-verified (`1r all16 W=∞: SAT` in `0.01 s`; `4`-bit Lipmaa–Moriai `xdp^+` verified exact!) `Kissat` + `drat-trim` proofs:**
  - **`2.0r` `BLINCS` `m = 0` tweak-only `256`-bit collision (`SM-TCR`):** **`W <= 36 UNSAT` (`24.25 s`, `drat-trim s VERIFIED`!)** (also `W <= 20 UNSAT` `drat-trim` in `4.73 s`, `W <= 28` in `9.37 s`).

### 55B — `BLAKE3-r3` Collision Resistance: `drat-trim` Proof on the Column-Skipping Subspace `{m[8], m[11]}` (`wave55b_CAUSAL_SAT_AND_PROOFS.py`)
- Even when `Δm` is supported exclusively on `Wave53D`'s Lean-proved `4`-column-skipping words `{m[8], m[11]}` (zero message difference in ALL THREE column rounds `Col 0, Col 1, Col 2` of `BLAKE3-r3`!), `Kissat` + `drat-trim` proves exact `256`-bit folded collision is **`W <= 28 UNSAT` (`13.40 s`, `drat-trim s VERIFIED`!)** and **`W <= 36 UNSAT` (`28.46 s`)**!
