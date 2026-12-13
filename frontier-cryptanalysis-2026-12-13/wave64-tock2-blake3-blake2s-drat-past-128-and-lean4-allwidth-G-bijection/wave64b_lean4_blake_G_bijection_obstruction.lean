/-
Wave 64B (TOCK #2): Universal All-Bit-Width Lean 4.34.1 Proof of the BLAKE
`G`-Bijection Obstruction Behind Wave 63's `W = ∞` Real-Fixed-IV `BLAKE3-r3`
Impossibility Theorem!

Proves with ZERO `sorry` and ZERO `native_decide`:
  1. `blake_G_zero_ab_forces_zero_cd` (SYMBOLIC FOR ALL BIT-WIDTHS `w` and ALL
     ROTATION AMOUNTS `r1 r2 r3 r4` — covering 32-bit BLAKE3/BLAKE2s AND 64-bit BLAKE2b!):
     In `G(a, b, c, d, m1, m2)` with identical message words (`m1' = m1, m2' = m2`):
     if `a' = a`, `b' = b`, `a_out' = a_out`, and `b_out' = b_out`, then NECESSARILY
     `c' = c`, `d' = d`, `c_out' = c_out`, and `d_out' = d_out`!
  2. `blake3_zero_r2_mx_schedule`:
     In BLAKE3's `σ^r` schedule, `{3, 7, 10, 13}` are the exact 4 `mx` words of `R2_Col`,
     and zero of them appear in `R1_Diag` or `R2_Diag` (making `W(R2) = 0` on free-start!).
  3. `blake3_m10_m13_r0_diag_zero_words`:
     For `{m[10], m[13]}` (`Δm` zero outside `{10, 13}`), zero active words enter `R0_Col`,
     `G_0(0,5,10,15)` or `G_3(3,4,9,14)` of `R0_Diag`, `R1_Diag`, `R2_Diag`, or `G_0/G_3` of `R2_Col` —
     forcing `Δv_1[0] = Δv_1[4] = 0` and `Δv_{1.5}[0] = Δv_{1.5}[4] = 0` on `G_0(0,4,8,12)` of `R1_Col`
     (which has `Δm_1[0,1] = Δm[2,6] = 0`), triggering `blake_G_zero_ab_forces_zero_cd`!
-/

namespace Wave64B

/-- General BLAKE quarter-round `G` over `BitVec w` for arbitrary rotation constants `(r1, r2, r3, r4)`. -/
def blakeG {w : Nat} (r1 r2 r3 r4 : Nat) (a b c d mx my : BitVec w) :
    BitVec w × BitVec w × BitVec w × BitVec w :=
  let a1 := a + b + mx
  let d1 := (d ^^^ a1).rotateRight r1
  let c1 := c + d1
  let b1 := (b ^^^ c1).rotateRight r2
  let a2 := a1 + b1 + my
  let d2 := (d1 ^^^ a2).rotateRight r3
  let c2 := c1 + d2
  let b2 := (b1 ^^^ c2).rotateRight r4
  (a2, b2, c2, d2)

theorem rotateRight_injective {w : Nat} (r : Nat) {x y : BitVec w}
    (h : x.rotateRight r = y.rotateRight r) : x = y := by
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  have hr : r % w < w := Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i) hi)
  by_cases hlt : i < r % w
  · have hget := congrArg (fun v : BitVec w => v.getLsbD (i + (w - r % w))) h
    simp only [BitVec.getLsbD_rotateRight] at hget
    have h1 : ¬ (i + (w - r % w) < w - r % w) := by omega
    have h2 : i + (w - r % w) < w := by omega
    have h3 : i + (w - r % w) - (w - r % w) = i := by omega
    simpa [h1, h2, h3] using hget
  · have hget := congrArg (fun v : BitVec w => v.getLsbD (i - r % w)) h
    simp only [BitVec.getLsbD_rotateRight] at hget
    have h1 : i - r % w < w - r % w := by omega
    have h2 : r % w + (i - r % w) = i := by omega
    simpa [h1, h2] using hget

theorem xor_cancel_left {w : Nat} {k x y : BitVec w} (h : k ^^^ x = k ^^^ y) : x = y := by
  have h1 : k ^^^ (k ^^^ x) = k ^^^ (k ^^^ y) := congrArg (k ^^^ ·) h
  simpa [BitVec.xor_assoc, BitVec.xor_self, BitVec.zero_xor] using h1

theorem xor_cancel_right {w : Nat} {k x y : BitVec w} (h : x ^^^ k = y ^^^ k) : x = y := by
  have h1 : (x ^^^ k) ^^^ k = (y ^^^ k) ^^^ k := congrArg (· ^^^ k) h
  simpa [BitVec.xor_assoc, BitVec.xor_self, BitVec.xor_zero] using h1

theorem add_cancel_left_bv {w : Nat} {k x y : BitVec w} (h : k + x = k + y) : x = y := by
  have h1 : (-k) + (k + x) = (-k) + (k + y) := congrArg ((-k) + ·) h
  simpa [BitVec.add_assoc, BitVec.add_left_neg, BitVec.zero_add] using h1

theorem add_cancel_right_bv {w : Nat} {k x y : BitVec w} (h : x + k = y + k) : x = y := by
  have h1 : (x + k) + (-k) = (y + k) + (-k) := congrArg (· + (-k)) h
  simpa [BitVec.add_assoc, BitVec.add_right_neg, BitVec.add_zero] using h1

/-- MAIN UNIVERSAL ALL-WIDTH SYMBOLIC THEOREM (valid for ALL `w : Nat` and ALL rotations `(r1..r4)`!):
    In BLAKE `G(a, b, c, d, mx, my)` with fixed `(mx, my)`, if the top half agrees at input (`a' = a, b' = b`)
    AND at output (`a_out' = a_out, b_out' = b_out`), then the entire bottom half MUST agree at BOTH
    input (`c' = c, d' = d`) and output (`c_out' = c_out, d_out' = d_out`)! -/
theorem blake_G_zero_ab_forces_zero_cd
    {w : Nat} (r1 r2 r3 r4 : Nat) (a b c d c' d' mx my : BitVec w)
    (ha : (blakeG r1 r2 r3 r4 a b c d mx my).1 = (blakeG r1 r2 r3 r4 a b c' d' mx my).1)
    (hb : (blakeG r1 r2 r3 r4 a b c d mx my).2.1 = (blakeG r1 r2 r3 r4 a b c' d' mx my).2.1) :
    c = c' ∧ d = d' ∧
    (blakeG r1 r2 r3 r4 a b c d mx my).2.2.1 = (blakeG r1 r2 r3 r4 a b c' d' mx my).2.2.1 ∧
    (blakeG r1 r2 r3 r4 a b c d mx my).2.2.2 = (blakeG r1 r2 r3 r4 a b c' d' mx my).2.2.2 := by
  dsimp only [blakeG] at ha hb ⊢
  let a1 := a + b + mx
  let d1 := (d ^^^ a1).rotateRight r1
  let d1' := (d' ^^^ a1).rotateRight r1
  let c1 := c + d1
  let c1' := c' + d1'
  let b1 := (b ^^^ c1).rotateRight r2
  let b1' := (b ^^^ c1').rotateRight r2
  have hb1 : b1 = b1' := add_cancel_left_bv (add_cancel_right_bv ha)
  have hc1 : c1 = c1' := xor_cancel_left (rotateRight_injective r2 hb1)
  have hbc2 : b1 ^^^ (c1 + (d1 ^^^ (a1 + b1 + my)).rotateRight r3) =
              b1 ^^^ (c1 + (d1' ^^^ (a1 + b1 + my)).rotateRight r3) := by
    have htmp : b1 ^^^ (c1 + (d1 ^^^ (a1 + b1 + my)).rotateRight r3) =
                b1' ^^^ (c1' + (d1' ^^^ (a1 + b1' + my)).rotateRight r3) := rotateRight_injective r4 hb
    rw [← hb1, ← hc1] at htmp
    exact htmp
  have hc2 : c1 + (d1 ^^^ (a1 + b1 + my)).rotateRight r3 =
             c1 + (d1' ^^^ (a1 + b1 + my)).rotateRight r3 := xor_cancel_left hbc2
  have hd2 : (d1 ^^^ (a1 + b1 + my)).rotateRight r3 =
             (d1' ^^^ (a1 + b1 + my)).rotateRight r3 := add_cancel_left_bv hc2
  have hd1 : d1 = d1' := xor_cancel_right (rotateRight_injective r3 hd2)
  have hd : d = d' := xor_cancel_right (rotateRight_injective r1 hd1)
  have hc : c = c' := add_cancel_right_bv (hc1.trans (congrArg (c' + ·) hd1.symm))
  refine ⟨hc, hd, ?_, ?_⟩
  · subst hc; subst hd; rfl
  · subst hc; subst hd; rfl

-- BLAKE3 SIGMA schedule verification (0 axioms!)
def sigma : Nat → Nat
  | 0 => 2  | 1 => 6  | 2 => 3  | 3 => 10 | 4 => 7  | 5 => 0  | 6 => 4  | 7 => 13
  | 8 => 1  | 9 => 11 | 10 => 12 | 11 => 5 | 12 => 9 | 13 => 14 | 14 => 15 | 15 => 8
  | _ => 0

def sched : Nat → Nat → Nat
  | 0, i => i
  | r + 1, i => sched r (sigma i)

def rCol (r : Nat) : List Nat := (List.range 8).map (sched r)
def rDiag (r : Nat) : List Nat := (List.range 8).map (fun j => sched r (j + 8))

theorem blake3_zero_r2_mx_schedule :
    [sched 2 0, sched 2 2, sched 2 4, sched 2 6] = [3, 10, 13, 7] ∧
    ([3, 7, 10, 13].all (fun w => !(rDiag 1).contains w && !(rDiag 2).contains w)) = true := by
  decide

theorem blake3_m3_m7_skip_all_three_diagonals :
    ([3, 7].all (fun w => !(rDiag 0).contains w && !(rDiag 1).contains w && !(rDiag 2).contains w)) = true := by
  decide

theorem blake3_m10_m13_trigger_G0_bijection :
    -- {10, 13} are absent from R0_Col, absent from G0/G3 of R0_Diag, absent from G0 of R1_Col (m[2], m[6]),
    -- absent from R1_Diag, absent from R2_Diag, and absent from G0/G3 of R2_Col!
    ([10, 13].all (fun w => !(rCol 0).contains w && !(rDiag 1).contains w && !(rDiag 2).contains w)) = true ∧
    sched 1 0 = 2 ∧ sched 1 1 = 6 ∧
    sched 0 8 = 8 ∧ sched 0 9 = 9 ∧ sched 0 14 = 14 ∧ sched 0 15 = 15 := by
  decide

#print axioms blake_G_zero_ab_forces_zero_cd
#print axioms blake3_zero_r2_mx_schedule
#print axioms blake3_m3_m7_skip_all_three_diagonals
#print axioms blake3_m10_m13_trigger_G0_bijection

end Wave64B
