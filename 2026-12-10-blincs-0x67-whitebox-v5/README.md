# BLINCS (`SLINCS-128[BLAKE3f, BLAKE3]`, `PID = 0x67`) White-Box Cryptanalysis Suite (V5, 2026-12-10)

## Question
Quantify algebraic degree/integral saturation (Sun–Wang–Wang CBDP), large-sample multi-bit DL / fixed-key `SM-UD` / boomerang / sequential `PRF_S` / multi-block `h_1` distinguisher noise floors (`N = 2^30` / `2^28`), exact DRAT-verified Round-0 differential and single-trail Wallén linear bounds, and concrete non-Markov Xu et al. (`2022/135`) carry-coupling phenomena across every `BLINCS` (`PID = 0x67`) call shape on a 64-thread AMD Threadripper PRO 7975WX (`x86-workhorse`).

## Commits & References
- Normative Spec (Paper 1) & Generic Reduction (Paper 2): `d4fcdbcc1b11f68d895b9c3effc2ca7b96185e6b` (`BLINCS_SPEC.tex` SHA-256 `6359b74d...e749`, `SLINCS_GENERIC_REDUCTION.tex` SHA-256 `3af7cbde...10c2`)
- White-Box & Rationale Paper (Paper 3 V5): `devonjonte/blincs-paper:feat/paper-blincs-0x67-whitebox` @ `6dd7811f5c6648e33e44126bf2ba23559a414f5c` (`servil-software-factory/blincs-paper#114`)
- Hardened Rust implementation: `devonjonte/signet:feat/blincs-0x67` @ `8b2ab1c4367aafe3ef68c560707b93b01172a8a2` (`servil-software-factory/blincs#32`)

## Commands (run on `x86-workhorse`, 64 threads)
- Study 1 (CBDP): `python3 exp2_cbdp_sat.py` (Kissat + `drat-trim`; 4-bit exhaustive ANF self-test `14 == 14`; 0 timeouts; 5 DRAT UNSAT certs) -> `exp2_out.txt`
- Study 2 (Large-sample sweeps): `gcc -O3 -march=native -fopenmp exp1_4_workhorse.c -lm -o exp1_4 && ./exp1_4` -> `exp1_4_out.txt`; `gcc -O3 -march=native -fopenmp exp1b_perkey.c -lm -o exp1b && ./exp1b` -> `exp1b_perkey_out.txt` (independent ChaCha20-20 PRNG; `BLINCS_SPEC` Table 9 KAT self-test PASS)
- Study 3 (DRAT R0 diff & single-trail Wallén linear): `python3 exp3_par_drat.py` -> `exp3_par_out.txt`
- Study 4 (Top-K clustering, 1,000-key Z3 Xu audit, `2^33`-pair empirical carry boost): `python3 exp3_drat_xu_clustering.py` -> `exp3b_out.txt`, `python3 exp3b_xu_1000.py` -> `exp3b_xu_1000_out.txt`, `gcc -O3 -march=native -fopenmp exp3c_carry_boost.c -o exp3c && ./exp3c` -> `exp3c_out.txt`

## Verdict
- **Study 1 (CBDP):** Full-space CBDP saturates by `HR = 3` on `PRF_S`, `C_1`, and `C_2` (`data || addr_8`), whereas `drat-trim` certifies UNSAT degree bounds `<= 255` on `addr_8 || data` and `<= 509` on `h_1` at `HR = 3` (saturating at `HR = 4`). Practical 32-bit cubes lag by 1–2 `HR` on `m[8]`/`m[15]`; `0x4` 9-bit `pair` cube (`96/128 -> 0/128`) matches empirics bit-for-bit.
- **Study 2 (Large-sample sweeps):** All 14 pre-registered `N = 2^30` DL regimes (`M = 37,632`, Bonferroni `z_crit = 5.562`, floor `|c| < 2^-12.52`) are noise by `HR = 3` (`PRF_S`), `HR = 4` (`C_1`/`C_2 d||a`), and `HR = 5` (`C_2 a||d`/`h_1`). Fixed-key `0x9` `SM-UD` (`64 x 2^24`) has `0/64` keys `> 5σ` at `HR >= 2`. `N = 2^28` quartets show deterministic `PRF_msg` `+862,484σ` (`HR=2`) / `+2,438σ` (`HR=3`) vs. hedged negative control `-0.11σ` (`HR=2`). Multi-block `h_1` (`N = 2^28`) is noise at `HR >= 3`.
- **Study 3 (DRAT R0):** Exact R0 diff `w* = 25` (`PRF_S`/`C_1`) vs. `1` (`a||d`/`h_1`); single-trail Wallén R0 UNSAT@16 (`|cor|^2 <= 2^-34`) with `HR=1` CNF consistency check (`9.70σ` hull on random `V^0` collapsing to noise under fixed `IV_B3, t=0`).
- **Study 4 (Xu et al. 2022/135):** `C_1` R0 (`w = 25`) is `483/1,000` SAT / `517/1,000` UNSAT with `423/1,000` flipping across `w = 4` steps; relaxed `C_2 w = 23` is `0/1,000` SAT on sampled keys; `2^33` pairs measure `1.80x` Markov mean on 16 SAT keys (up to `6.75x`, 95% CI `[0.92x, 2.67x]`), `0` hits on 16 UNSAT keys, unconditional `0.87x` (`[0.44x, 1.29x]`).

## Posted
- PR `servil-software-factory/blincs-paper#114` (`#issuecomment-7589808114`)
