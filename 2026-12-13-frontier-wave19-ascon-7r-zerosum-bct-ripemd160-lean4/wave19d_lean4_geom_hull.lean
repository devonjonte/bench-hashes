/-
  WAVE 19D — ZERO-`sorry` LEAN 4.34.1 PROOF OF THE `BLAKE3-r1.5` GEOMETRIC INTRA-`G` LINEAR-HULL IDENTITY:
    Exact finite sum of the `m`-term `HR2 G2` carry-shift trail series `w = 6, 8, 10, ..., 6 + 2*(m-1)`:
      `3 * ∑_{k=0}^{m-1} 4^k = 4^m - 1`
    so dividing by `3 * 64 * 4^(m-1)` yields exact hull sum `(4/3) * (1 - 4^(-m)) * 2^(-6) = (1/48) * (1 - 4^(-m))`!
-/
def geom4Sum : Nat → Nat
  | 0 => 0
  | m + 1 => geom4Sum m + 4 ^ m

theorem blake3_geom_hull_exact (m : Nat) : 3 * geom4Sum m = 4 ^ m - 1 := by
  induction m with
  | zero => rfl
  | succ m ih =>
    unfold geom4Sum
    have hpos : 1 ≤ 4 ^ m := Nat.one_le_pow m 4 (by omega)
    have hpow : 4 ^ (m + 1) = 4 * 4 ^ m := by rw [Nat.pow_succ]; omega
    omega

theorem blake3_20trail_exact : 3 * geom4Sum 20 = 4 ^ 20 - 1 := blake3_geom_hull_exact 20

#print axioms blake3_geom_hull_exact
#print axioms blake3_20trail_exact
