# Wave 126 (TOCK 33): Lean `4.34.1` `SHA-256` Double-Commutator Uniqueness (`b = 31`) & Universal All-Width `3w`-Bit Free `(W[13..15])` `7`-Word Back-Compensation

- **Date:** `2026-12-14`
- **Phase:** `TOCK 33` (`devonjonte/hash-collision-frontier @ dde7fb2`, `git-bolt` BLAKE3 `1bd17d74...`)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7705231248`
- **Spend:** `$2.36` (`14` turns); cumulative Waves 1–126: **`$300.18`** (`2,108` turns)

## Deliverables (Verified in `devonjonte/hash-collision-frontier @ dde7fb2`)

1. **Two new zero-`sorry`, zero-`native_decide`, zero-`Classical.choice` (`[propext, Quot.sound]`) Lean `4.34.1` theorems in `proofs/Sha2ScheduleAndRecords.lean` (`90 → 92` checked theorems across `5` modules):**
   - `HashFrontier.Sha2.sha256_commutator_exact_4bits_and_double_commutator_unique_b31`: proves `s1(s0(2^b)) = s0(s1(2^b))` holds for exact `4/32` bits `b ∈ {28, 29, 30, 31}`, the second-order `W[26]` commutator `s1(s0(s0(2^b))) ⊕ s0(s1(s0(2^b)))` vanishes **uniquely at `b = 31` (`0x80000000`)** (exact defects `0xa0000000, 0x40000000, 0x80000000` at `b = 28, 29, 30`), and kernel-verifies concrete modular `39`-round `9`-word schedules for `b = 29` and `b = 30`.
   - `HashFrontier.Sha2.sha2_all_width_r39_free_w13_w14_w15_7word_backcomp_invariance`: universal **all-bit-width** (`∀ w : Nat`, arbitrary `f0, f1 : BitVec w → BitVec w`) symbolic proof that replacing `(W[13], W[14], W[15])` with ANY `3w` bits (`96` free bits on `SHA-256`, `192` on `SHA-512`) and back-solving `W[6..0]` in `7` modular subtractions preserves **`W[16..27]` bit-for-bit** AND **all `12` trailing zeros `U[27..38] = U'[27..38]` identically**.
2. **Verification:** All `5` Lean `4.34.1` modules (`92` checked theorems), all `5` Python tool self-tests, both `tools/sha3_sweeper.c` paths, all `3` JSON datasets (`datasets/sha256_r39_r40_optima_and_bounds.json`, `README.md`, `GUIDE.md` synced), and `git-bolt check --strict --no-shallow HEAD` OK.
