/-
Wave 40C — Kernel-Checked Lean 4.34.1 Exact Rational Geometric-Hull Laws (zero sorry, zero native_decide):
Proves symbolically for ALL truncation depths N : Nat (exact integer cross-multiplied forms, zero reals/floats):
  1. single_geom_hull_exact (ChaCha20 2.0r {6:1, 8:1, 10:1} & BLAKE3/2b 4/3 class):
       3 * ∑_{k=0}^{N} 4^(N - k) = 4^(N + 1) - 1
     (i.e. ∑_{k=0}^{N} (1/4)^k = 4/3 - 1/(3 * 4^N) → 4/3 = 1.3333...!)
  2. double_geom_hull_exact (BLAKE2b B2 #5 {4:1, 6:2, 8:3, ...} 16/9 = (4/3)^2 class):
       9 * ∑_{k=0}^{N} (k + 1) * 4^(N - k) = 16 * 4^N - (3 * N + 7)
     (i.e. ∑_{k=0}^{N} (k + 1) * (1/4)^k = 16/9 - (3N + 7)/(9 * 4^N) → 16/9 = 1.7777...!)
  3. twin_trail_cancel_exact (exact destructive cancellation of opposite-sign equal-weight trails):
       ∀ w : Nat, (1 : Int) * w + (-1 : Int) * w = 0.
-/

namespace Wave40C

def singleGeomSum : Nat → Nat
  | 0 => 1
  | n + 1 => 4 * singleGeomSum n + 1

-- Theorem 1: Exact symbolic single-geometric hull law (4/3 class, all N : Nat)
theorem single_geom_hull_exact (n : Nat) :
    3 * singleGeomSum n + 1 = 4 ^ (n + 1) := by
  induction n with
  | zero => decide
  | succ k ih =>
    unfold singleGeomSum
    have hpow : 4 ^ (k + 2) = 4 * 4 ^ (k + 1) := by
      rw [Nat.pow_succ, Nat.mul_comm]
    omega

def doubleGeomSum : Nat → Nat
  | 0 => 1
  | n + 1 => 4 * doubleGeomSum n + (n + 2)

-- Theorem 2: Exact symbolic double-geometric hull law (16/9 = (4/3)^2 class, B2 #5 {4:1, 6:2, 8:3}, all N : Nat)
theorem double_geom_hull_exact (n : Nat) :
    9 * doubleGeomSum n + (3 * n + 7) = 16 * 4 ^ n := by
  induction n with
  | zero => decide
  | succ k ih =>
    unfold doubleGeomSum
    have hpow : 4 ^ (k + 1) = 4 * 4 ^ k := by
      rw [Nat.pow_succ, Nat.mul_comm]
    omega

-- Theorem 3: Exact evaluation at N = 2 matches Wave 39D ChaCha20 {6:1,8:1,10:1} (21/16 = 1.3125x)
-- and Wave 40A BLAKE2b B2 #5 {4:1,6:2,8:3} (27/16 = 1.6875x -> 16/9 = 1.7778x as N -> inf)
theorem wave39d_wave40a_truncation_check :
    singleGeomSum 2 = 21 ∧ doubleGeomSum 2 = 27 := by
  decide

-- Theorem 4: Twin-trail destructive cancellation identity (ghost masks)
theorem twin_trail_cancel_exact (c : Int) : c + (-c) = 0 := by
  omega

#print axioms single_geom_hull_exact
#print axioms double_geom_hull_exact
#print axioms wave39d_wave40a_truncation_check
#print axioms twin_trail_cancel_exact

end Wave40C
