/-
Wave 38D — Universal Symbolic Lean 4.34.1 Theorems (zero sorry, zero native_decide, zero bv_decide):
Proves our Wave 37A Step-7 Modular Relaxation Theorem symbolically for ALL w-bit words (covering BOTH
32-bit SHA-256 and 64-bit SHA-512 simultaneously for arbitrary n : Nat!):
  1. step7_modular_diff_universal: For ALL n-bit words d7_1, t1_7, delta,
       ((d7_1 + delta) + t1_7) - (d7_1 + t1_7) = delta.
  2. step18_dw18_zero_universal: For ANY s0-fixed point (s0(W3 + delta) - s0(W3) = delta) and ANY W[7],
       dW18 = (s0(W3 + delta) - s0(W3)) + (e8_1 - e8_2) = 0.
  3. step9_ch_zero_universal: For ALL n-bit words e9, e8_1, e8_2, g9,
       if e9 &&& (e8_1 ^^^ e8_2) = 0 then Ch(e9, e8_2, g9) = Ch(e9, e8_1, g9).
  4. step10_ch_zero_universal: For ALL n-bit words e10, f10, e8_1, e8_2,
       if e10 &&& (e8_1 ^^^ e8_2) = (e8_1 ^^^ e8_2) then Ch(e10, f10, e8_2) = Ch(e10, f10, e8_1).
-/

namespace Wave38D

def ch {n : Nat} (x y z : BitVec n) : BitVec n := (x &&& y) ^^^ ((~~~x) &&& z)

-- Theorem 1: Universal n-bit Step-7 modular difference preservation (zero carry condition on W[7]!)
theorem step7_modular_diff_universal {n : Nat} (d7_1 t1_7 delta : BitVec n) :
    ((d7_1 + delta) + t1_7) - (d7_1 + t1_7) = delta := by
  have h1 : (d7_1 + delta) + t1_7 = delta + (d7_1 + t1_7) := by
    rw [BitVec.add_assoc, BitVec.add_comm delta t1_7, ← BitVec.add_assoc, BitVec.add_comm]
  rw [h1, BitVec.sub_eq_add_neg, BitVec.add_assoc, ← BitVec.sub_eq_add_neg, BitVec.sub_self, BitVec.add_zero]

-- Theorem 2: Universal n-bit Step-18 cancellation for ANY s_0 fixed point & ANY unconstrained W[7]!
theorem step18_dw18_zero_universal {n : Nat} (s0 : BitVec n → BitVec n)
    (W3 delta d7_1 t1_7 : BitVec n)
    (hfp : s0 (W3 + delta) - s0 W3 = delta) :
    let e8_1 := d7_1 + t1_7
    let e8_2 := (d7_1 + delta) + t1_7
    let dW11 := e8_1 - e8_2
    (s0 (W3 + delta) - s0 W3) + dW11 = 0 := by
  intro e8_1 e8_2 dW11
  have he : e8_2 = e8_1 + delta := by
    change (d7_1 + delta) + t1_7 = (d7_1 + t1_7) + delta
    rw [BitVec.add_assoc, BitVec.add_comm delta t1_7, ← BitVec.add_assoc]
  rw [hfp]
  change delta + (e8_1 - e8_2) = 0
  rw [he, BitVec.sub_eq_add_neg, ← BitVec.add_assoc, BitVec.add_comm delta e8_1,
      ← BitVec.sub_eq_add_neg, BitVec.sub_self]
  rfl

-- Theorem 3: Universal n-bit Step-9 Ch cancellation under arbitrary M8 = e8_1 ^^^ e8_2
theorem step9_ch_zero_universal {n : Nat} (e9 e8_1 e8_2 g9 : BitVec n)
    (hmask : e9 &&& (e8_1 ^^^ e8_2) = 0) :
    ch e9 e8_2 g9 = ch e9 e8_1 g9 := by
  unfold ch
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  have hm : (e9 &&& (e8_1 ^^^ e8_2)).getLsbD i = (0 : BitVec n).getLsbD i := by rw [hmask]
  simp only [BitVec.getLsbD_and, BitVec.getLsbD_xor, BitVec.getLsbD_not] at hm ⊢
  cases he9 : e9.getLsbD i <;> cases h1 : e8_1.getLsbD i <;> cases h2 : e8_2.getLsbD i <;>
    simp_all

-- Theorem 4: Universal n-bit Step-10 Ch cancellation under arbitrary M8 = e8_1 ^^^ e8_2
theorem step10_ch_zero_universal {n : Nat} (e10 f10 e8_1 e8_2 : BitVec n)
    (hmask : e10 &&& (e8_1 ^^^ e8_2) = (e8_1 ^^^ e8_2)) :
    ch e10 f10 e8_2 = ch e10 f10 e8_1 := by
  unfold ch
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  have hm : (e10 &&& (e8_1 ^^^ e8_2)).getLsbD i = (e8_1 ^^^ e8_2).getLsbD i := by rw [hmask]
  simp only [BitVec.getLsbD_and, BitVec.getLsbD_xor, BitVec.getLsbD_not] at hm ⊢
  cases he10 : e10.getLsbD i <;> cases h1 : e8_1.getLsbD i <;> cases h2 : e8_2.getLsbD i <;>
    simp_all

#print axioms step7_modular_diff_universal
#print axioms step18_dw18_zero_universal
#print axioms step9_ch_zero_universal
#print axioms step10_ch_zero_universal

end Wave38D
