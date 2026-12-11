/-
  HurdleProofs.lean — Pure Lean 4.34.1 Machine-Checked Structural Hurdle Proofs
  for:
    1. 40-Step SHA-256 Collision Hurdle (Unconditional Re-ignition & Shift Obstruction)
    2. 3-Round BLAKE3 Collision Hurdle (K2 Uniqueness & Round-2 Full-Diagonal Collapse)

  Zero `sorry`, zero `native_decide`, zero external dependencies (Lean 4.34.1 core only).
-/

namespace StructuralHurdles

abbrev W32 := BitVec 32

def rotr32 (x : W32) (n : Nat) : W32 := BitVec.rotateRight x n
def rotl32 (x : W32) (n : Nat) : W32 := BitVec.rotateLeft x n

theorem w32_add_left_cancel {k x y : W32} (h : k + x = k + y) : x = y := by
  have := congrArg (fun z => (-k) + z) h
  simpa [BitVec.add_assoc, BitVec.add_left_neg, BitVec.zero_add] using this

theorem w32_add_right_cancel {k x y : W32} (h : x + k = y + k) : x = y := by
  have := congrArg (fun z => z + (-k)) h
  simpa [BitVec.add_assoc, BitVec.add_right_neg, BitVec.add_zero] using this

theorem w32_xor_left_cancel {k x y : W32} (h : k ^^^ x = k ^^^ y) : x = y := by
  have := congrArg (fun z => k ^^^ z) h
  simpa [BitVec.xor_assoc, BitVec.xor_self, BitVec.zero_xor] using this

theorem w32_xor_right_cancel {k x y : W32} (h : x ^^^ k = y ^^^ k) : x = y := by
  have := congrArg (fun z => z ^^^ k) h
  simpa [BitVec.xor_assoc, BitVec.xor_self, BitVec.xor_zero] using this

theorem rotr32_xor (x y : W32) (n : Nat) :
    rotr32 (x ^^^ y) n = rotr32 x n ^^^ rotr32 y n := by
  ext i hi
  simp only [rotr32, BitVec.getElem_rotateRight, BitVec.getElem_xor]
  split <;> rfl

theorem rotl32_rotr32 (z : W32) (n : Nat) : rotl32 (rotr32 z n) n = z := by
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  simp only [rotl32, rotr32, BitVec.getLsbD_rotateLeft, BitVec.getLsbD_rotateRight]
  have hlt : i < 32 := hi
  have hm : n % 32 < 32 := Nat.mod_lt n (by decide)
  by_cases h1 : i < n % 32
  · have h2 : 32 - n % 32 + i < 32 := by omega
    have h3 : ¬ (32 - n % 32 + i < 32 - n % 32) := by omega
    have h4 : 32 - n % 32 + i - (32 - n % 32) = i := by omega
    simp [hlt, h1, h2, h3, h4]
  · have h3 : i - n % 32 < 32 - n % 32 := by omega
    have h4 : n % 32 + (i - n % 32) = i := by omega
    simp [hlt, h1, h3, h4]

theorem rotr32_injective {x y : W32} {n : Nat} (h : rotr32 x n = rotr32 y n) : x = y := by
  have hl := congrArg (fun z => rotl32 z n) h
  rwa [rotl32_rotr32, rotl32_rotr32] at hl

theorem xor_interchange (a b c d : W32) :
    (a ^^^ b) ^^^ (c ^^^ d) = (a ^^^ c) ^^^ (b ^^^ d) := by
  ext i hi
  simp only [BitVec.getElem_xor]
  cases a[i] <;> cases b[i] <;> cases c[i] <;> cases d[i] <;> rfl

-- PART 1: SHA-256 40-STEP STRUCTURAL HURDLE (EXACT ALGEBRAIC CORE)

def sha256_s0 (x : W32) : W32 :=
  rotr32 x 7 ^^^ rotr32 x 18 ^^^ (x >>> 3)

def sha256_s1 (x : W32) : W32 :=
  rotr32 x 17 ^^^ rotr32 x 19 ^^^ (x >>> 10)

def iterS0 : Nat → W32 → W32
  | 0, x => x
  | n + 1, x => sha256_s0 (iterS0 n x)

def sha256_s0_inv (y : W32) : W32 :=
  iterS0 1 y ^^^ iterS0 3 y ^^^ iterS0 9 y ^^^ iterS0 11 y ^^^
  iterS0 13 y ^^^ iterS0 19 y ^^^ iterS0 31 y

theorem ushr3_xor (x y : W32) : (x ^^^ y) >>> 3 = (x >>> 3) ^^^ (y >>> 3) := by
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  simp only [BitVec.getLsbD_ushiftRight, BitVec.getLsbD_xor]

theorem sha256_s0_xor (x y : W32) :
    sha256_s0 (x ^^^ y) = sha256_s0 x ^^^ sha256_s0 y := by
  unfold sha256_s0
  rw [rotr32_xor, rotr32_xor, ushr3_xor]
  rw [xor_interchange (rotr32 x 7) (rotr32 y 7) (rotr32 x 18) (rotr32 y 18)]
  rw [xor_interchange (rotr32 x 7 ^^^ rotr32 x 18) (rotr32 y 7 ^^^ rotr32 y 18) (x >>> 3) (y >>> 3)]

theorem iterS0_xor (n : Nat) (x y : W32) :
    iterS0 n (x ^^^ y) = iterS0 n x ^^^ iterS0 n y := by
  induction n with
  | zero => rfl
  | succ k ih => simp only [iterS0, ih, sha256_s0_xor]

theorem sha256_s0_inv_xor (x y : W32) :
    sha256_s0_inv (x ^^^ y) = sha256_s0_inv x ^^^ sha256_s0_inv y := by
  unfold sha256_s0_inv
  rw [iterS0_xor, iterS0_xor, iterS0_xor, iterS0_xor, iterS0_xor, iterS0_xor, iterS0_xor]
  rw [xor_interchange (iterS0 1 x) (iterS0 1 y)]
  rw [xor_interchange (iterS0 1 x ^^^ iterS0 3 x) (iterS0 1 y ^^^ iterS0 3 y)]
  rw [xor_interchange (iterS0 1 x ^^^ iterS0 3 x ^^^ iterS0 9 x) (iterS0 1 y ^^^ iterS0 3 y ^^^ iterS0 9 y)]
  rw [xor_interchange (iterS0 1 x ^^^ iterS0 3 x ^^^ iterS0 9 x ^^^ iterS0 11 x) (iterS0 1 y ^^^ iterS0 3 y ^^^ iterS0 9 y ^^^ iterS0 11 y)]
  rw [xor_interchange (iterS0 1 x ^^^ iterS0 3 x ^^^ iterS0 9 x ^^^ iterS0 11 x ^^^ iterS0 13 x) (iterS0 1 y ^^^ iterS0 3 y ^^^ iterS0 9 y ^^^ iterS0 11 y ^^^ iterS0 13 y)]
  rw [xor_interchange (iterS0 1 x ^^^ iterS0 3 x ^^^ iterS0 9 x ^^^ iterS0 11 x ^^^ iterS0 13 x ^^^ iterS0 19 x) (iterS0 1 y ^^^ iterS0 3 y ^^^ iterS0 9 y ^^^ iterS0 11 y ^^^ iterS0 13 y ^^^ iterS0 19 y)]

def bitMask (x : W32) : Nat → W32
  | 0 => 0
  | k + 1 =>
    let prev := bitMask x k
    if x.getLsbD k then prev ^^^ (1#32 <<< k) else prev

theorem getLsbD_bitMask (x : W32) (n i : Nat) (hi : i < 32) :
    (bitMask x n).getLsbD i = (decide (i < n) && x.getLsbD i) := by
  induction n with
  | zero => simp [bitMask]
  | succ k ih =>
    simp only [bitMask]
    split
    · rename_i hk
      rw [BitVec.getLsbD_xor, ih]
      by_cases hik : i = k
      · subst hik
        simp [hk, hi]
      · have hlt : (i < k + 1) ↔ (i < k) := by omega
        have h1 : (1#32 <<< k).getLsbD i = false := by
          rw [BitVec.getLsbD_shiftLeft]
          by_cases hge : k ≤ i
          · have hgt : i - k ≠ 0 := by omega
            simp [hi, BitVec.getLsbD_one, hgt]
          · simp [hi, hge]
        simp [h1, hlt]
    · rename_i hk
      rw [ih]
      by_cases hik : i = k
      · subst hik
        simp [hk]
      · have hlt : (i < k + 1) ↔ (i < k) := by omega
        simp [hlt]

theorem bitMask_32_eq (x : W32) : bitMask x 32 = x := by
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  rw [getLsbD_bitMask x 32 i hi]
  simp [hi]

theorem s0_inv_s0_basis : ∀ (k : Nat), k < 32 →
    sha256_s0_inv (sha256_s0 (1#32 <<< k)) = (1#32 <<< k)
  | 0, _ => rfl | 1, _ => rfl | 2, _ => rfl | 3, _ => rfl
  | 4, _ => rfl | 5, _ => rfl | 6, _ => rfl | 7, _ => rfl
  | 8, _ => rfl | 9, _ => rfl | 10, _ => rfl | 11, _ => rfl
  | 12, _ => rfl | 13, _ => rfl | 14, _ => rfl | 15, _ => rfl
  | 16, _ => rfl | 17, _ => rfl | 18, _ => rfl | 19, _ => rfl
  | 20, _ => rfl | 21, _ => rfl | 22, _ => rfl | 23, _ => rfl
  | 24, _ => rfl | 25, _ => rfl | 26, _ => rfl | 27, _ => rfl
  | 28, _ => rfl | 29, _ => rfl | 30, _ => rfl | 31, _ => rfl
  | _ + 32, h => absurd h (by omega)

theorem s0_inv_s0_bitMask (x : W32) (n : Nat) (hn : n ≤ 32) :
    sha256_s0_inv (sha256_s0 (bitMask x n)) = bitMask x n := by
  induction n with
  | zero =>
    change sha256_s0_inv (sha256_s0 0#32) = 0#32
    rfl
  | succ k ih =>
    have hk : k < 32 := by omega
    simp only [bitMask]
    split
    · rw [sha256_s0_xor, sha256_s0_inv_xor, ih (by omega), s0_inv_s0_basis k hk]
    · exact ih (by omega)

/-- Theorem 1.1: SHA-256 σ₀ is a bijection (explicitly left-invertible) on BitVec 32. -/
theorem sha256_s0_left_inv (x : W32) : sha256_s0_inv (sha256_s0 x) = x := by
  have h := s0_inv_s0_bitMask x 32 (Nat.le_refl 32)
  rwa [bitMask_32_eq] at h

theorem sha256_s0_injective {x y : W32} (h : sha256_s0 x = sha256_s0 y) : x = y := by
  have := congrArg sha256_s0_inv h
  rwa [sha256_s0_left_inv, sha256_s0_left_inv] at this

def sha256_expand_step (w_m2 w_m7 w_m15 w_m16 : W32) : W32 :=
  sha256_s1 w_m2 + w_m7 + sha256_s0 w_m15 + w_m16

/-- Theorem 1.2 (Unconditional Re-ignition at Step 40 / t = 39). -/
theorem sha256_r39_reignites_at_step40
    (w37 w32 w24 w24' w23 : W32) (hne : w24 ≠ w24') :
    sha256_expand_step w37 w32 w24 w23 ≠ sha256_expand_step w37 w32 w24' w23 := by
  intro heq
  unfold sha256_expand_step at heq
  have h1 := w32_add_right_cancel heq
  have h2 := w32_add_left_cancel h1
  exact hne (sha256_s0_injective h2)

/-- Theorem 1.3 (Front-Vise Boundary Obstruction at W_16). -/
theorem sha256_shift_boundary_obstruction
    (w14 w9 w9' w1 w0 : W32) (hne : w9 ≠ w9') :
    sha256_expand_step w14 w9 w1 w0 ≠ sha256_expand_step w14 w9' w1 w0 := by
  intro heq
  unfold sha256_expand_step at heq
  have h1 := w32_add_right_cancel heq
  have h2 := w32_add_right_cancel h1
  exact hne (w32_add_left_cancel h2)

-- PART 2: BLAKE3 3-ROUND STRUCTURAL HURDLE (EXACT ALGEBRAIC CORE)

def blake3_G (a b c d x y : W32) : W32 × W32 × W32 × W32 :=
  let a1 := a + b + x
  let d1 := rotr32 (d ^^^ a1) 16
  let c1 := c + d1
  let b1 := rotr32 (b ^^^ c1) 12
  let a2 := a1 + b1 + y
  let d2 := rotr32 (d1 ^^^ a2) 8
  let c2 := c1 + d2
  let b2 := rotr32 (b1 ^^^ c2) 7
  (a2, b2, c2, d2)

/-- Theorem 2.1 (Uniqueness of K2 Round-0 Cancellation). -/
theorem blake3_G_injective_in_msg
    (a b c d x y x' y' : W32)
    (h : blake3_G a b c d x y = blake3_G a b c d x' y') :
    x = x' ∧ y = y' := by
  unfold blake3_G at h
  simp only [Prod.mk.injEq] at h
  obtain ⟨ha2, _hb2, _hc2, hd2⟩ := h
  have hd1_xor := rotr32_injective hd2
  rw [ha2] at hd1_xor
  have hd1 := w32_xor_right_cancel hd1_xor
  have ha1 := w32_xor_left_cancel (rotr32_injective hd1)
  have hx := w32_add_left_cancel ha1
  have hy : y = y' := by
    rw [ha1] at ha2
    exact w32_add_left_cancel ha2
  exact ⟨hx, hy⟩

/-- Theorem 2.2 (Round-2 Complete 4-Output Activation by w4 in R2_Col0.y). -/
theorem blake3_G_y_diff_activates_all_four_outputs
    (a b c d x y y' : W32) (hy : y ≠ y') :
    let (a2, b2, c2, d2) := blake3_G a b c d x y
    let (a2', b2', c2', d2') := blake3_G a b c d x y'
    a2 ≠ a2' ∧ b2 ≠ b2' ∧ c2 ≠ c2' ∧ d2 ≠ d2' := by
  dsimp only [blake3_G]
  have ha2 : a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y ≠
             a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y' :=
    fun h => hy (w32_add_left_cancel h)
  have hd2 : rotr32 (rotr32 (d ^^^ (a + b + x)) 16 ^^^ (a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y)) 8 ≠
             rotr32 (rotr32 (d ^^^ (a + b + x)) 16 ^^^ (a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y')) 8 :=
    fun h => ha2 (w32_xor_left_cancel (rotr32_injective h))
  have hc2 : c + rotr32 (d ^^^ (a + b + x)) 16 + rotr32 (rotr32 (d ^^^ (a + b + x)) 16 ^^^ (a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y)) 8 ≠
             c + rotr32 (d ^^^ (a + b + x)) 16 + rotr32 (rotr32 (d ^^^ (a + b + x)) 16 ^^^ (a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y')) 8 :=
    fun h => hd2 (w32_add_left_cancel h)
  have hb2 : rotr32 (rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16 + rotr32 (rotr32 (d ^^^ (a + b + x)) 16 ^^^ (a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y)) 8)) 7 ≠
             rotr32 (rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16 + rotr32 (rotr32 (d ^^^ (a + b + x)) 16 ^^^ (a + b + x + rotr32 (b ^^^ (c + rotr32 (d ^^^ (a + b + x)) 16)) 12 + y')) 8)) 7 :=
    fun h => hc2 (w32_xor_left_cancel (rotr32_injective h))
  exact ⟨ha2, hb2, hc2, hd2⟩

def msgPerm (i : Nat) : Nat :=
  match i with
  | 0 => 2  | 1 => 6  | 2 => 3  | 3 => 10
  | 4 => 7  | 5 => 0  | 6 => 4  | 7 => 13
  | 8 => 1  | 9 => 11 | 10 => 12 | 11 => 5
  | 12 => 9 | 13 => 14 | 14 => 15 | 15 => 8
  | _ => 0

/-- Theorem 2.3: Under MSG_PERM^2, w4 lands at slot 1 (R2_Col0.y) and w5 at slot 9 (R2_Diag0.y). -/
theorem blake3_r2_placement_w4_w5 :
    msgPerm (msgPerm 1) = 4 ∧ msgPerm (msgPerm 9) = 5 := by
  constructor <;> rfl

#print axioms sha256_s0_injective
#print axioms sha256_r39_reignites_at_step40
#print axioms sha256_shift_boundary_obstruction
#print axioms blake3_G_injective_in_msg
#print axioms blake3_G_y_diff_activates_all_four_outputs
#print axioms blake3_r2_placement_w4_w5

end StructuralHurdles
