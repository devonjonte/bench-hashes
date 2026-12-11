# When Trails Align: Exact Signed Linear Hulls, Coherent Interference, and Coupled-Carry Ghosts in Symmetric Primitives (2026-12-11)

Companion reproducibility archive for `WHEN_TRAILS_ALIGN.pdf` (`v1.2`), cited by `BLINCS_WHITEBOX.pdf` (`v3.1`, `servil-software-factory/blincs-paper#119`).

## Contents
- `WHEN_TRAILS_ALIGN.{tex,pdf}` (`v1.2`, 12 pp., 0 LaTeX warnings/overfulls, 0 hygiene hits)
- `ArxSignedHulls.lean` (13 Lean 4.34.1 theorems, zero `sorry`, zero `native_decide`, pure Lean core)
- `allsat_hull.cpp` (CaDiCaL shell-by-shell projected AllSAT enumerator with variable freezing)
- `signed_arx_core.py`, `exp1`–`exp7` Python SAT/AllSAT/Z3/C generators, raw `.log` files, and exact `.json` spectra across BLAKE3, ChaCha, SHA-256, SHA-3/Keccak (`p[200]`, `p[400]`, `f[1600]`), and SPECK-64/128
- `drat_certs/`: 5 `drat-trim`-verified UNSAT `.cnf` + `.drat` proof certificates (`BLAKE3_HR4_ep0_w52`, `BLAKE3_HR4_ep1_w56`, `SHA256_4s_exact_allw`, `Keccak400_2r_h0_allw`, `Keccak400_2r_h2_allw`)
- `reviews/`: 5 isolated fresh-context DJB-persona referee transcripts (`v1.0` -> `v1.1` -> `v1.2`)
- `SHA256SUMS` and `BLAKE3SUMS`: dual cryptographic manifests verified via `sha256sum -c` and `b3sum -c`

## Key Verified Results
1. Generalized LSB carry-fork involution law (Lean 4 `generalized_lsb_carry_fork_iff`, `involution_hull_sum_zero`, `wallen_nbit_walsh_exact`) + `drat-trim` involution-break bounds on 2-round `BLAKE3` (`ep0`: exact zero through `w<=52`, breaks `w<=56`; `ep1`: exact zero through `w<=56`, breaks `w<=60`; `ep2`/`ep3`: `+144/-0` and `+146/-0` partial sums through `w<=32`).
2. NIST FIPS 180-4 `SHA-256`: `SHA256_2s_Kflip` (`w<=22`, 625 trails) shows a `248x` (`7.96` b; real silicon `253x`, `7.98` b) deterministic interference swing and sign inversion from FIPS `K_0, K_1` vs. `K_r=0`, matching real silicon within `1.04 sigma` and `0.21 sigma`; `SHA256_4s_hull` is `drat-trim`-certified all-weights exact zero (`0.004s`, silicon `z_0 = 0.7`).
3. Keyed control `SPECK-64/128` (128 keys x `N=2^24`/key): Pearson `r = 0.99991` (5r) and `r = 0.99030` (6r) across a `12.05`-bit (`4,200x`) weak-key-to-lucky-key spread.
4. NIST FIPS 202 `SHA-3 / Keccak`: `Keccak-p[200]` (`+2.00` b constructive at `90 sigma` & `-0.92` b destructive at `67 sigma`), `Keccak-p[400]` (two `drat-trim`-certified all-weights exact-zero hulls verified at `0.4` / `0.6 sigma` + constructive at `56 sigma`), and `Keccak-f[1600]` (`K1600_2r_L0b0` verified at `N=2^30`, `z_0=15.20`, `z_pred=-0.80`).
5. Coupled-carry differential ghosts on 3-input `BLAKE3` (`0xA`): `1/1` (`HR=2`, `0/2^28` real hits vs. `4.19M` expected) and **all `718/718`** (`HR=3`) trails proven globally UNSAT in Z3 (`5.4s`).
