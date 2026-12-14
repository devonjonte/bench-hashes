# Wave 122 (TOCK 31): Lean `4.34.1` `SHA256-r39/r40` `GF(2)` Phase-Transition Proofs, `3` New `drat-trim` Receipts, & Toolkit Spruce-Up

- **Date:** `2026-12-14`
- **Phase:** `TOCK 31` (`devonjonte/hash-collision-frontier @ 8ff9bef`, `git-bolt` BLAKE3 `5b0d947a8653...`)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7701739796`
- **Spend:** `$1.49` (`23` turns); cumulative Waves 1–122: **`$290.02`** (`2,031` turns)

## Deliverables (Verified in `devonjonte/hash-collision-frontier @ 8ff9bef`)

1. **Two new zero-`sorry`, zero-`native_decide`, zero-`Classical.choice` (`[propext, Quot.sound]`) Lean `4.34.1` theorems in `proofs/Sha2ScheduleAndRecords.lean` (`86 → 88` checked theorems across `5` modules):**
   - `HashFrontier.Sha2.sha256_gf2_39r_sparse_eigen_schedule_and_r40_forced_w0_msb`: verifies the `39`-round `25`-bit, `9`-active-word `GF(2)` eigen-schedule (`W[0..7]=0`, `W[27..38]=0`) and proves universally over all `w0 : BitVec 32` that shifting it one step to `40` rounds zeroes `W[16]` if and only if `w0 = 0x80000000` (breaking the zero prefix while zeroing `W[28..39]`).
   - `HashFrontier.Sha2.sha256_r39_concrete_modular_9word_eigen_witness`: kernel-verifies the concrete modular `39`-round FIPS 180-4 message pair `(w121_r39_M1, w121_r39_M2)` lifting the `25`-bit eigen-schedule with zero carry bleed across all `39` steps (`W[0..7]=W'[0..7]`, `9` active words, `W[27..38]=W'[27..38]`).
2. **Three new independently checked `drat-trim` (`s VERIFIED`) receipts (`18 → 21` receipts in `datasets/drat_receipts.tsv`):**
   - `SHA256-r40` `s16_q15_tail9_NAF5` (`15.71 s`, `s VERIFIED`)
   - `SHA256-r40` `s18_q13_w39nz_NAF4` (`11.26 s`, `s VERIFIED`)
   - `SHA256-r40` `s19_q12_w39nz_NAF3` (`1.00 s`, `s VERIFIED`)
3. **Toolkit spruce-up & simplification (`tools/sha2_naf_schedule_sat.py`, `datasets/`, `README.md`, `GUIDE.md`):**
   - Added `--require-last-nz` and `--gf2-phase-transition` (and self-test assertions) to `tools/sha2_naf_schedule_sat.py`.
   - Removed stale v1 `.lean` filenames (`Blake3R3.lean`, `Sha256R39R40.lean`, `Sha2Lmin9AndSha512.lean`) and superseded `23`-step witness from `datasets/`, and synced the exact `502/512` (`hw = 10`) `SHA-512` hex words in `datasets/sha256_r39_r40_optima_and_bounds.json`.
   - Updated `README.md` and `GUIDE.md` with live public HashSmash full-ordinary-collision target baselines (`BLAKE3-r3` untouched, `SHA256-r39` `86.50`b, `SHA256-r40` untouched, `SHA3-256-r6` `107`b) and crisp attack-class terminology throughout.
   - `./verify_all.sh` GREEN (`5` Lean modules / `88` checked theorems, all `5` Python tool self-tests, both `tools/sha3_sweeper.c` paths, all `3` JSON datasets).
