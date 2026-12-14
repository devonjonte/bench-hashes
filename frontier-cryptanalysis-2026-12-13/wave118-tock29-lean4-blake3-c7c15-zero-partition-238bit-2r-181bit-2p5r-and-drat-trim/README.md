# Wave 118 (`TOCK 29`): Lean `4.34.1` Symbolic `Δc7 = Δc15 = 0` Fold-Partition Theorem, `47v63B` `2.0r` `238 / 256` & `2.5r` `181 / 256` Records, & `3` New `drat-trim` UNSAT Receipts

**Date:** `2026-12-14` · **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7698898146`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7698898146) · **Toolkit commit:** [`devonjonte/hash-collision-frontier @ 73dfe04b`](https://github.com/devonjonte/hash-collision-frontier/commit/73dfe04b1fd7ea7e5bf90acd12260140d2bd3a68) (`git-bolt` BLAKE3 `b27304803d84ff1914dba4d1c5b21356bfc45a2790360b3b747244444354dc31`)

## Summary (`84` Checked Lean `4.34.1` Theorems Across `5` Modules, `18` `drat-trim` Receipts, `0 sorry`, `0 native_decide`, `./verify_all.sh` 100% GREEN!)
1. **Universal Symbolic `Δc7 = Δc15 = 0` Fold-Partition Theorem (`HashFrontier.Blake3.blake3_r1_diag_g5_g7_c7c15_zero_fold_partition`, `[propext, Quot.sound]` — ZERO `Classical.choice`!):**
   - Proves symbolically for ALL states `(sA, sB)` with `Δc7 = Δc15 = 0` that BOTH `G_4` and `G_6` are `100%` identical, annihilating all `128 / 128` bits of folded digest words `{0, 2, 5, 7}` identically (`0 = 0`) and eliminating the `4`-bit `G_5` floor!
2. **Zero-Cruft World-Record Replacement (`HashFrontier.Blake3.blake3_2r_238bit_and_2p5r_181bit_real_iv_47v63_records`):**
   - Replaces superseded `62v63B` `226 / 256` (`hw = 30`) with kernel-verified real official fixed-IV `47v63B` (`Δm[4]=+16, Δm[5]=-16`, strict zero-padding `m[12..15]=0`, `m[11]<2^{24}`) records: `1.0r` FULL `512/512`, exact `Δc7 = Δc15 = 0` & `Δc3 = -0x00100001`, `Δc11 = +0x00100001`, **`2.0r` `238 / 256` (`hw = 18`, `2^{-165.28}`)**, AND **`2.5r` `181 / 256` (`hw = 75`, `2^{-36.07}`)**!
3. **`tools/blake3_arx_sat.py` `--g-audit double-zero-c7c15` + `3` New `drat-trim` (`s VERIFIED!`) Receipts (`datasets/drat_receipts.tsv` → `18` total):**
   - `double-zero-c7c15 --delta 16 --max-hw 32` (`UNSAT 0.31 s`, `s VERIFIED!` — exact floor `33`!)
   - `double-zero-c7c15 --delta 1` & `--delta 0x20000` (`UNSAT 0.02 s`, `s VERIFIED!` — `b ∈ {0} ∪ [17..31]` impossible!)
   - `double-zero-c3c11 --delta 2 --max-hw 55` (`UNSAT 0.15 s`, `s VERIFIED!` — exact floor `56`!)
