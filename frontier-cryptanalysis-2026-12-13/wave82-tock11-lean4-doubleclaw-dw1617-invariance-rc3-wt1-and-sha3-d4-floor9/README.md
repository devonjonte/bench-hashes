# Wave 82 (`TOCK 11` — Defensive Lean `4.34.1` Formalization & `hash-collision-frontier` Sync): Four New Zero-`Classical.choice` Proofs — All-Width `Sha2DoubleClaw` `dW[16..17]` Invariance, `RC[3]` Weight-`1` Asymmetry, and `SHA3-256` & `TurboSHAKE128` `digAsym(A_4) = 9` Floor Witnesses

- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7684632774`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7684632774)
- **Public cryptanalyst repo sync:** [`devonjonte/hash-collision-frontier@6cba4c09ba30a1544b9aef88900c42ac1b2912a7`](https://github.com/devonjonte/hash-collision-frontier/commit/6cba4c09ba30a1544b9aef88900c42ac1b2912a7) (`git-bolt` BLAKE3 `c54587d3b91f36a13ed20c225b67f55629cf96d1317b1fb65faeefad63aa30e6`, `./verify_all.sh` GREEN: **`8` Lean `4.34.1` modules, `56` `#print axioms` headline theorems / `145` total declarations, `0 sorry`, `0 native_decide`**)
- **Wave 82 spend delta:** **`$1.00` / `8` turns** (cumulative Waves 1–82 + public repo: **`$190.72` / `1,266` turns**)

---

## 1. Four New Zero-`sorry`, Zero-`native_decide`, Zero-`Classical.choice` Lean `4.34.1` Proofs

All four theorems depend **exclusively** on `[propext, Quot.sound]` (`0 sorry`, `0 native_decide`, `0 Classical.choice`):

1. **`Sha2DoubleClaw.sha2_double_claw_preserves_dw16_dw17`** (`Sha2DoubleClaw.lean`, `1.008 s` compile):
   - Purely symbolic **all-bit-width** (`BitVec w`) proof over arbitrary `s0, s1, S1, K, f2`, arbitrary `iv, core`, and ALL `3w + (w - hw(ΔE[9]))` neutral perturbations `(a0, e5', e6', e7')`:
     ```lean
     sha2Expand1 s0 s1 mL 16 - sha2Expand1 s0 s1 mR 16 = (s1 (wL 14) - s1 (wR 14)) + (wL 9 - wR 9) ∧
     sha2Expand1 s0 s1 mL 17 - sha2Expand1 s0 s1 mR 17 = (s1 (wL 15) - s1 (wR 15)) + (wL 10 - wR 10)
     ```
   - Formally proves that BOTH expanded modular differences `dW[16]` and `dW[17]` stay `100%` invariant across all Double-Claw neutral perturbations for `SHA-256`, `SHA-512`, `SHA-224`, and `SHA-384`, isolating `W[18]` (via `σ_1(W[16])`) as the exact first step where downstream schedule filtering activates.
2. **`HashFrontier.DifflenBlake3AndKeccakSym.keccak_rc3_halflane_asym_weight_one`** (`DifflenBlake3AndKeccakSym.lean`, `1.390 s` compile):
   - Proves `(RC[3] ^^^ rol64u RC[3] 32).toUInt32 = 0x00008000` and `pop32(...) = 1` (`bit 15` only).
3. **`HashFrontier.DifflenBlake3AndKeccakSym.sha3_256_1blk_100pct_sym_a2_and_d4_floor9_witness`**:
   - Kernel-verifies our concrete `135`-byte FIPS 202 `SHA3-256` (`0x86` padding, `8` zero capacity lanes) witness achieving `100%` `32`-bit half-lane symmetry across all `25/25` lanes at `A_2` AND hitting the **exact `4`-round theoretical floor `digAsym(A_4) = 9`** (`119 / 128` symmetric digest bit-pairs, lanes 2 & 3 `100%` symmetric, all `20 / 20` varying `4`-round asymmetry bits zeroed!).
4. **`HashFrontier.DifflenBlake3AndKeccakSym.turboshake128_1blk_100pct_sym_a2_and_d4_floor9_witness`**:
   - Kernel-verifies our concrete `167`-byte RFC 9861 `TurboSHAKE128` (`0x9F` padding, `4` zero capacity lanes, from our `2^{178}` exact affine family) witness hitting `full_asym(A_2) = 0` AND `digAsym(A_4) = 9` (`119 / 128` symmetric!).
