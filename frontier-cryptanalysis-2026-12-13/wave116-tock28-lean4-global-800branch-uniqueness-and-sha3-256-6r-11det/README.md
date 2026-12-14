# Wave 116 (`TOCK 28`): Lean `4.34.1` Global `1 / 800`-Branch Uniqueness Upgrade & Symbolic `6 / 24`-Round `FIPS 202` `SHA3-256` (`11 / 256` Det.) + `SHA3-224` (`9 / 224` Det.) Theorem

**Date:** `2026-12-14` · **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7697449128`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7697449128) · **Toolkit commit:** [`devonjonte/hash-collision-frontier @ 0dd747d8`](https://github.com/devonjonte/hash-collision-frontier/commit/0dd747d82e6cb84792ec88dfd8d09044f59e42fe) (`git-bolt` BLAKE3 `895b155a84572d3e57f46ea67d25f14a1ea4eec19a739f297dfbb6a1f5b8b549`)

## Summary (`83` Checked Lean `4.34.1` Theorems Across `5` Modules, `0 sorry`, `0 native_decide`, `./verify_all.sh` 100% GREEN!)
1. **In-Place Global `1 / 800`-Branch Uniqueness Upgrade (`HashFrontier.Keccak.keccak_f1600_unique_miracle_orbit_3134_hw12_dB4`):**
   - Extended our `50`-orbit uniqueness theorem in-place (zero new bloat!) to prove **`count800BranchesLe12 = 1`**: across **all `50 × 16 = 800` valid `χ_3` output branches** of `2`-bit `ker(θ)` `ΔA_3` states in `Keccak-f[1600]`, **uniquely `1 / 800`** — `(3, 1) + (3, 4)` at zero `χ_3` expansion (`hw(ΔA_4) = 2`) — achieves `hw(ΔB_4) ≤ 12` (`hw(ΔB_4) = 12, hw(V_5) = 24`).
2. **Symbolic `6 / 24`-Round `FIPS 202` `SHA3-256` & `SHA3-224` Theorem (`HashFrontier.Keccak.keccak_f1600_cyc0_hw5_sha3_256_6r_11det_and_sha3_224_9det`):**
   - Applies our universal `keccak_round_kv_affine_hull_sound` twice from `dA4_cyc0_hw5` (`hw = 5`, arising from `cyc0`'s `DDT[20][16]` `χ_3` annihilation!) to prove symbolically for **every** `1,600`-bit state pair `(A_4, B_4)` with `A_4 ⊕ B_4 = dA4_cyc0_hw5` and **every** pair of round constants `rc_4, rc_5 : BitVec 64`:
     - `5` rounds: **`231` deterministic zeros + `9` deterministic ones = `240 / 256` deterministic digest bits**;
     - **`6 / 24` rounds (`25.0%` of full official `FIPS 202` `SHA3-256` / `SHA3-224`!):** **`5` zero + `6` one = `11 / 256` deterministic `SHA3-256` digest bits** (`500/500` live-verified on `135`-B messages) AND **`3` zero + `6` one = `9 / 224` deterministic `SHA3-224` digest bits** (`65,029/65,029` live-verified on `143`-B messages)!
