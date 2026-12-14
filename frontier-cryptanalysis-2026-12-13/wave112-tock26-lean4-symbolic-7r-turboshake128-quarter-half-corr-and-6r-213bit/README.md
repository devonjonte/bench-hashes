# Wave 112 (`TOCK 26`): Symbolic Lean `4.34.1` Formalization of `7 / 12`-Round (`58.3%`) `±1/4` & `-1/2` `TurboSHAKE128` Break, `6r` `213/256` Replacement, & `13/17`-Zero `SHA-256` Upgrade

**Date:** `2026-12-14` · **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7695674588`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7695674588) · **Toolkit commit:** [`devonjonte/hash-collision-frontier @ 8cd4ddfb`](https://github.com/devonjonte/hash-collision-frontier/commit/8cd4ddfb7505b46cce3f051535c94e35a7a410ed) (`git-bolt` BLAKE3 `d0c94d25260d77f709c1dafbb95ae7bdcfde916e05fffa8210f535b80f76776e`)

## Summary (`79` Checked Lean `4.34.1` Theorems Across `5` Modules, `0 sorry`, `0 native_decide`, `./verify_all.sh` 100% GREEN!)
1. **Zero-Axiom Exact `χ_5` Bias Theorem (`HashFrontier.Keccak.chi5_det_b0_quarter_and_half_corr`):**
   - Proves constructively (`0` axioms!) that when the linear input difference `ΔB0 = k0` to `out = B0 ⊕ (~B1 & B2)` is deterministic, `Δout = k0` holds on exactly `10 / 16 = 5/8` uniform `(b1, b2, db1, db2)` inputs (**exact correlation `±1/4`**, `~16` pairs!), and on exactly `6 / 8 = 3/4` when ALSO `db1 = false` or `db2 = false` (**exact correlation `±1/2`**, `~4` pairs!).
2. **Symbolic `7 / 12`-Round (`58.3%`) `ΔB_6` Lock Theorem (`HashFrontier.Keccak.keccak_f1600_7r_v5_locks_b6_quarter_and_half_corr`):**
   - Factored `keccakLinearBV` / `keccakLinearKV` / `keccak_linear_kv_sound` cleanly out of `keccak_round_kv_affine_hull_sound` (zero duplication!).
   - Proves symbolically for **all** `1,600`-bit states `(A_5, B_5)` and **all** round constants `rc_5` (covering both `RFC 9861` `TurboSHAKE128` at `7/12 = 58.3%` and `FIPS 202` `SHAKE128` at `7/24`) that zeroing:
     - **ONLY `2` `V_5` bits** (`(1,2,36), (2,3,31)`) locks `ΔB_6[(2,0,13)] = 0` (`+1/4`, live `+255.97σ`);
     - **`4` `V_5` bits** locks `ΔB_6[(1,0,14)] = 0` (`+1/4`) & `ΔB_6[(3,0,59)] = 1` (`-1/4`);
     - **`15` `V_5` bits** locks `ΔB_6[(3,0,52)] = 1 ∧ ΔB_6[(4,0,52)] = 0` (`-1/2`);
     - **`16` `V_5` bits (`M_DIG16`)** locks **`134` zero + `12` one = `146 / 256` deterministic `6`-round (`50.0%`) digest bits**.
3. **Zero-Cruft `6r` `213 / 256` Witness Replacement (`HashFrontier.Keccak.rfc9861_turboshake128_6r_213bit_and_4r_full_hw2_dA4`):**
   - Replaced `211/256` (`hw = 45`) with our new official `RFC 9861` `TurboSHAKE128` (`RC[12..17]`, `167` B, `pad = 0x9F`) **`213 / 256` (`hw = 43`, `2^{-92.41}`)** + `4r` full `256/256` + `hw(ΔA_4) = 2` kernel witness.
4. **In-Place `SHA-256` `13/17`-Zero Schedule Upgrade (`HashFrontier.Sha2.sha256_24step_full_collision_and_dw25_dw26_zero`):**
   - Extended our verified real fixed-IV `24`-step `SHA-256` theorem in-place (zero new bloat!) to certify all **`13 / 17` zero expanded words `W[16..23], W[25], W[26], W[28], W[30], W[32]`** (noting `sha256_s0_hw2_fixed_point_witness` already covered `0x00040001#32`!).
