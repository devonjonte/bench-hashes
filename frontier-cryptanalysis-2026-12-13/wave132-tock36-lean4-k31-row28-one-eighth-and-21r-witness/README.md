# Wave 132 (TOCK 36): Lean `4.34.1` Formalization of `K_31` Exact `Row 28` (`1/8` vs `K_P` `9/128`) & `21`-Round Concrete `K_31` Full-Schedule Witness (`95` Theorems, `29` Receipts)

- **Date:** `2026-12-14`
- **Phase:** `TOCK 36` (`devonjonte/hash-collision-frontier @ dad8c48`, `git-bolt` BLAKE3 `18f8a3de...`)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7708845233`
- **Spend:** `$1.77` (`15` turns); cumulative Waves 1–132: **`$311.34`** (`2,205` turns)

## Deliverables (Verified in `devonjonte/hash-collision-frontier @ dad8c48`, `./verify_all.sh` GREEN!)

1. **`proofs/Sha2ScheduleAndRecords.lean` (`25 → 27` checked theorems; total `93 → 95`, `0 sorry`, `0 native_decide`):**
   - **`sha256_r39_row28_b31_zero_carry_and_exact_one_eighth_vs_b30_nine_over_128`:** Proves symbolically over ALL `2^{32}` words `W26 : BitVec 32` that `W26 + 2^{31} = W26 ⊕ 2^{31}` (zero carry!) and `s1(W26 + 2^{31}) - s1(W26) = 0x00205000 ↔ s1(W26) &&& 0x00205000 = 0` (`Pr = 1/8 = 2^{-3.000000}`), alongside the exact full-rank `7/7` `128`-state count `(8, 1)` for `K_P` (`b = 30`: `9/128 = 2^{-3.830075}`), proving `K_31` strictly beats `K_P` on Row 28 by exact ratio `16 / 9` (`+0.830075` bits).
   - **`sha256_r39_k31_concrete_steps18_38_full_schedule_collision_witness`:** Bit-exact `21`-round (`Steps 18..38`) `K_31 flip-b0` collision witness with full FIPS 180-4 `SHA-256` message expansion (`W[26..38]`: `ΔW[24] = +0x06020000`, `ΔW[26] = 0x80000000`, all `12/12` `W[27..38]` equal, all `256/256` output bits equal at Step `38`; `[propext, Quot.sound]`).
2. **Synced `datasets/sha256_r39_r40_optima_and_bounds.json`, `README.md`, & `GUIDE.md`** with the complete `K_31` exact rational scorecard and `128`-class partition (`0/128` dead classes, `+1.058894`b best / `+2.575312`b mean over `K_P`), and posted a follow-up to `@dariolina` on `devonjonte/bench-hashes#4`.
