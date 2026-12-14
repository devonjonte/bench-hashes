# Wave 128 (TOCK 34): Five Independent `drat-trim` (`s VERIFIED`) Certificates Past `128`-Bit Birthday on `BLAKE3-r3` Real `256`-Bit Output Hash

- **Date:** `2026-12-14`
- **Phase:** `TOCK 34` (`devonjonte/hash-collision-frontier @ 628eb50`, `git-bolt` BLAKE3 `e68c8cf3...`)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7705987626`
- **Spend:** `$0.95` (`7` turns); cumulative Waves 1–128: **`$302.03`** (`2,120` turns)

## Deliverables (Verified in `devonjonte/hash-collision-frontier @ 628eb50`)

1. **Five new independently checked `drat-trim` (`s VERIFIED`) certificates directly on the real `3.0`-round `256`-bit `BLAKE3-r3` output hash (`HR = 6`, `--target folded`, `--iv fixed`, `--free-r0`, `--msb-only`, replacing the `2` superseded `W ≤ 64` single-word entries → `24 → 27` `drat-trim` receipts in `datasets/drat_receipts.tsv`):**
   - `hr6_folded_m9_freeR0_W128` (`40.09 s`, `s VERIFIED`)
   - `hr6_folded_m11_freeR0_W128` (`37.83 s`, `s VERIFIED`)
   - `hr6_folded_m13_freeR0_W128` (`49.38 s`, `s VERIFIED`)
   - `hr6_folded_m15_freeR0_W128` (`38.81 s`, `s VERIFIED`)
   - `hr6_folded_9_11_13_15_freeR0_W80` (`19.43 s`, `s VERIFIED`)
2. **Synced `datasets/blake3_r3_bounds_and_witnesses.json`, `README.md`, and `GUIDE.md`** (zero-cruft replacement; `proofs/` unchanged from Wave 126's `92`-theorem GREEN `./verify_all.sh`; JSON datasets & Python KAT self-tests PASS; `git-bolt check --strict --no-shallow HEAD` OK).
