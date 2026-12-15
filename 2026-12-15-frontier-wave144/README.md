# Wave 144 (TOCK 42): `106` Lean `4.34.1` Theorems, `81` `drat-trim` Receipts, & Quarter-Trillion-State `sha3_a4_kv_sweeper.cpp`

- **Date:** `2026-12-15`
- **Phase:** `TOCK 42`
- **Public Toolkit Sync:** `devonjonte/hash-collision-frontier @ 461239d` (`./verify_all.sh` 100% GREEN!)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7725777622`

## Verified Results
1. **Lean `4.34.1` Theorems `#105–#106` (`106` total, `0 sorry`, `0 native_decide`):**
   - `Sha2.sha256_r39_k31_naf5_three_z_borrow_fibers_exact_and_disjoint`: pure symbolic `BitVec 32` proof that `Z_0 = 0x06020000`, `Z_2 = 0x0e020000`, and `Z_3 = 0x06060000` are exact, pairwise-disjoint Row-20 borrow fibers of `z - 0x06020000` (backing `K_31-NAF5` multi-carrier `2^{-67.716674}` = `97.1×` faster than `36`-carrier `K_P`).
   - `Blake3.blake3_r1_diag_g5_g7_47v63_hw2_folded_record_witness`: concrete `hw = 2` (`254/256`, `out[1]=0x00000001, out[3]=out[4]=0, out[6]=0x00004000`) joint `G_5 × G_7` witness beside `hw = 0 UNSAT [drat-trim]`.
2. **`7` New `drat-trim s VERIFIED` Receipts (`#75–#81`, `81` total):**
   - ALL `6 / 6` `2`-word pairs of `{m[9], m[11], m[13], m[15]}` (`1.84 × 10^{19}` arbitrary input diffs/pair): unrestricted non-MSB `BLAKE3-r3` `HR = 6` (`--target folded --free-r0`) `W(R1+R2) <= 32 UNSAT [drat-trim 52.8–90.0 s]`.
   - `SHA3-256-r6` `hw4_a4_surv0_of_272B_W_inf`: canonical `hw(ΔA_4) = 4` survivor `4,0,0;4,0,4;4,0,34;1,2,25` `2r W = ∞ UNSAT [drat-trim 0.00 s]`.
3. **New OpenMP C++20 Tool `tools/sha3_a4_kv_sweeper.cpp`:** Compiles cleanly and passes `--hw 2` (`20,000/20,000` = `1.28M` states) inside `./verify_all.sh`, and reproduces the `272.73B`-state `hw(ΔA_4) <= 4` sweep in `2.6 s` on 64 cores.
