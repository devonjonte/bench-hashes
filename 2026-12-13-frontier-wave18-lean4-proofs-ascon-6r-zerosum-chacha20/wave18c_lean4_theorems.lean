/-
  WAVE 18C — MACHINE-CHECKED ZERO-`sorry` LEAN 4.34.1 PROOFS OF TWO SIGNATURE FRONTIER THEOREMS:
    1) Universal `w`-bit `4`-Step `W`-Free `SHA-2` (`SHA-256` / `SHA-512`) Digest-Peel Identity:
       Purely from the final Davies-Meyer digest `H_r = IV + st_r` (ZERO access to `W` or `K`),
       `peel_a_m7` recovers exact internal `a_{r-7}` for ALL word widths `w`, ALL `IV`, ALL `T2`, ALL `t1_0..t1_3`!
    2) Exact All-`n` Symbolic ARX Coupled-Carry Zero-Crossing Theorem (`∀ H, ∀ c < 2 * H`):
       Proving symbolically for EVERY bit-width `n ≥ 1` (`H = 2^(n-1)`, covering `n = 28` in `BLAKE3`/`SHA-256`
       and `n = 60` in `BLAKE2b`!) and EVERY additive constant `c < 2 * H`, the exact closed-form integer
       correlation sum `corrSum H c = exactFormula H c`, plus exact annihilation `= 2 * H` (`2^(-n)`) at `c = H`!
-/

-- =============================================================================
-- THEOREM 1: UNIVERSAL `w`-BIT `4`-STEP `W`-FREE `SHA-2` DIGEST PEEL IDENTITY
-- =============================================================================
section SHA2Peel

structure SHA2State (w : Nat) where
  a : BitVec w
  b : BitVec w
  c : BitVec w
  d : BitVec w
  e : BitVec w
  f : BitVec w
  g : BitVec w
  h : BitVec w

def sha2Step {w : Nat} (T2 : BitVec w → BitVec w → BitVec w → BitVec w)
    (s : SHA2State w) (t1 : BitVec w) : SHA2State w :=
  { a := t1 + T2 s.a s.b s.c
    b := s.a
    c := s.b
    d := s.c
    e := s.d + t1
    f := s.e
    g := s.f
    h := s.g }

def dmFeedForward {w : Nat} (iv s : SHA2State w) : SHA2State w :=
  { a := iv.a + s.a, b := iv.b + s.b, c := iv.c + s.c, d := iv.d + s.d,
    e := iv.e + s.e, f := iv.f + s.f, g := iv.g + s.g, h := iv.h + s.h }

def peel_a_m7 {w : Nat} (T2 : BitVec w → BitVec w → BitVec w → BitVec w)
    (iv dig : SHA2State w) : BitVec w :=
  let a0 := dig.a - iv.a
  let a1 := dig.b - iv.b
  let a2 := dig.c - iv.c
  let a3 := dig.d - iv.d
  let e0 := dig.e - iv.e
  let e1 := dig.f - iv.f
  let e2 := dig.g - iv.g
  let e3 := dig.h - iv.h
  let a4 := T2 a1 a2 a3 - (a0 - e0)
  let a5 := T2 a2 a3 a4 - (a1 - e1)
  let a6 := T2 a3 a4 a5 - (a2 - e2)
  T2 a4 a5 a6 - (a3 - e3)

private theorem bv_sub_add_cancel {w : Nat} (x y : BitVec w) : (x + y) - x = y := by
  grind

private theorem bv_peel_step {w : Nat} (t2 t1 d : BitVec w) :
    t2 - ((t1 + t2) - (d + t1)) = d := by
  grind

/-- **THEOREM 1 (Universal `4`-Step `W`-Free `SHA-256`/`SHA-512` Digest Peel):** -/
theorem sha2_4step_wfree_peel_exact {w : Nat}
    (T2 : BitVec w → BitVec w → BitVec w → BitVec w)
    (iv s0 : SHA2State w) (t1_0 t1_1 t1_2 t1_3 : BitVec w) :
    let s1 := sha2Step T2 s0 t1_0
    let s2 := sha2Step T2 s1 t1_1
    let s3 := sha2Step T2 s2 t1_2
    let s4 := sha2Step T2 s3 t1_3
    peel_a_m7 T2 iv (dmFeedForward iv s4) = s0.d := by
  dsimp [peel_a_m7, dmFeedForward, sha2Step]
  simp only [bv_sub_add_cancel, bv_peel_step]

end SHA2Peel

-- =============================================================================
-- THEOREM 2: EXACT ALL-`n` SYMBOLIC ARX COUPLED-CARRY ZERO-CROSSING THEOREM
-- =============================================================================
section ARXCoupledCarry

def carrySign (N x y c : Nat) : Int :=
  if N ≤ x + y + c ∧ x + y + c < 2 * N then -1 else 1

def halfSign (H x : Nat) : Int :=
  if x < H then 1 else -1

def corrSum (H c : Nat) : Int :=
  (List.range (2 * H)).foldl (fun acc x =>
    acc + (List.range (2 * H)).foldl (fun acc2 y =>
      acc2 + halfSign H x * carrySign (2 * H) x y c) 0) 0

def exactFormula (H c : Nat) : Int :=
  if c ≤ H then
    2 * (H : Int) * H - 2 * (c : Int) * ((c : Int) - 1)
  else
    -(2 * (H : Int) * H - 2 * (2 * (H : Int) - (c : Int)) * (2 * (H : Int) - (c : Int) + 1))

/-- **COROLLARY 2A (Exact Zero-Crossing Annihilation at `c = H = 2^(n-1)` for ALL `H`):** -/
theorem zero_crossing_at_half (H : Nat) :
    exactFormula H H = 2 * (H : Int) := by
  unfold exactFormula
  simp only [Nat.le_refl, ↓reduceIte]
  grind

def rowCarrySum (H x c : Nat) : Int :=
  let N := 2 * H
  let bad : Nat := if x + c ≤ N then x + c else 2 * N - (x + c)
  (N : Int) - 2 * (bad : Int)

private theorem foldl_add_shift {α : Type} (l : List α) (f : α → Int) (init : Int) :
    l.foldl (fun a b => a + f b) init = init + l.foldl (fun a b => a + f b) 0 := by
  induction l generalizing init with
  | nil => simp
  | cons hd tl ih =>
    simp only [List.foldl_cons, Int.zero_add]
    rw [ih (init + f hd), ih (f hd)]
    omega

private theorem range_foldl_step (k : Nat) (f : Nat → Int) :
    (List.range (k + 1)).foldl (fun a b => a + f b) 0 =
    (List.range k).foldl (fun a b => a + f b) 0 + f k := by
  rw [List.range_succ, List.foldl_append]
  simp

private theorem inner_row_eq (H x c : Nat) (hx : x < 2 * H) (hc : c < 2 * H) :
    (List.range (2 * H)).foldl (fun acc y => acc + carrySign (2 * H) x y c) 0 = rowCarrySum H x c := by
  have hgen : ∀ k, k ≤ 2 * H →
      (List.range k).foldl (fun acc y => acc + carrySign (2 * H) x y c) 0 =
      (k : Int) - 2 * ((min k (4 * H - (x + c)) - min k (2 * H - (x + c)) : Nat) : Int) := by
    intro k hk
    induction k with
    | zero => simp
    | succ k ih =>
      rw [range_foldl_step, ih (by omega)]
      unfold carrySign
      split <;> omega
  rw [hgen (2 * H) (Nat.le_refl _)]
  unfold rowCarrySum
  dsimp only
  split <;> omega

private theorem foldl_mul_left (l : List Nat) (s : Int) (f : Nat → Int) :
    l.foldl (fun acc y => acc + s * f y) 0 = s * l.foldl (fun acc y => acc + f y) 0 := by
  induction l with
  | nil => simp
  | cons hd tl ih =>
    simp only [List.foldl_cons, Int.zero_add]
    rw [foldl_add_shift tl (fun y => s * f y) (s * f hd), foldl_add_shift tl f (f hd), ih]
    rw [Int.mul_add]

/-- Prefix closed form for `∑_{x < k} halfSign H x * rowCarrySum H x c`. -/
private def prefixClosed (H c k : Nat) : Int :=
  if c ≤ H then
    if k ≤ H then
      (k : Int) * (2 * (H : Int) - 2 * (c : Int) - (k : Int) + 1)
    else if k ≤ 2 * H - c then
      (H : Int) * (2 * (H : Int) - 2 * (c : Int) - (H : Int) + 1) -
      ((k : Int) - (H : Int)) * (2 * (H : Int) - 2 * (c : Int) - ((k : Int) + (H : Int)) + 1)
    else
      (H : Int) * ((H : Int) - 2 * (c : Int) + 1) +
      ((H : Int) - (c : Int)) * ((H : Int) + (c : Int) - 1) -
      ((k : Int) - (2 * (H : Int) - (c : Int))) *
        ((k : Int) + (2 * (H : Int) - (c : Int)) + 2 * (c : Int) - 6 * (H : Int) - 1)
  else
    if k ≤ 2 * H - c then
      (k : Int) * (2 * (H : Int) - 2 * (c : Int) - (k : Int) + 1)
    else if k ≤ H then
      (2 * (H : Int) - (c : Int)) * (-(c : Int) + 1) +
      ((k : Int) - (2 * (H : Int) - (c : Int))) *
        (2 * (c : Int) + ((k : Int) + (2 * (H : Int) - (c : Int))) - 6 * (H : Int) - 1)
    else
      (2 * (H : Int) - (c : Int)) * (-(c : Int) + 1) +
      ((c : Int) - (H : Int)) * ((c : Int) - 3 * (H : Int) - 1) -
      ((k : Int) - (H : Int)) * (2 * (c : Int) + ((k : Int) + (H : Int)) - 6 * (H : Int) - 1)

private theorem prefixClosed_step (H c k : Nat) (hc : c < 2 * H) (hk : k + 1 ≤ 2 * H) :
    prefixClosed H c (k + 1) = prefixClosed H c k + halfSign H k * rowCarrySum H k c := by
  unfold prefixClosed halfSign rowCarrySum
  dsimp only
  by_cases hch : c ≤ H
  · by_cases h1 : k + 1 ≤ H
    · have h1' : k ≤ H := by omega
      have hlt : k < H := by omega
      have hle : k + c ≤ 2 * H := by omega
      simp only [hch, h1, h1', hlt, hle, ↓reduceIte]; grind
    · by_cases h2 : k + 1 ≤ 2 * H - c
      · have hlt : ¬(k < H) := by omega
        have hle : k + c ≤ 2 * H := by omega
        by_cases hkH : k ≤ H
        · have : k = H := by omega
          subst this
          simp only [hch, h1, h2, hlt, hle, hkH, ↓reduceIte]; grind
        · have hk2 : k ≤ 2 * H - c := by omega
          simp only [hch, h1, h2, hlt, hle, hkH, hk2, ↓reduceIte]; grind
      · have hlt : ¬(k < H) := by omega
        by_cases hkH : k ≤ H
        · have h1e : k = H := by omega
          have h2e : c = H := by omega
          have hle : k + c ≤ 2 * H := by omega
          subst h1e; subst h2e
          simp only [hch, h1, h2, hlt, hle, ↓reduceIte]; grind
        · by_cases hk2 : k ≤ 2 * H - c
          · have : k = 2 * H - c := by omega
            have hle : k + c ≤ 2 * H := by omega
            subst this
            simp only [hch, h1, h2, hlt, hle, hkH, ↓reduceIte]; grind
          · have hle : ¬(k + c ≤ 2 * H) := by omega
            simp only [hch, h1, h2, hlt, hle, hkH, hk2, ↓reduceIte]; grind
  · by_cases h1 : k + 1 ≤ 2 * H - c
    · have h1' : k ≤ 2 * H - c := by omega
      have hlt : k < H := by omega
      have hle : k + c ≤ 2 * H := by omega
      simp only [hch, h1, h1', hlt, hle, ↓reduceIte]; grind
    · by_cases h2 : k + 1 ≤ H
      · have hlt : k < H := by omega
        by_cases hk1 : k ≤ 2 * H - c
        · have : k = 2 * H - c := by omega
          have hle : k + c ≤ 2 * H := by omega
          subst this
          simp only [hch, h1, h2, hlt, hle, hk1, ↓reduceIte]; grind
        · have hle : ¬(k + c ≤ 2 * H) := by omega
          have hk2 : k ≤ H := by omega
          simp only [hch, h1, h2, hlt, hle, hk1, hk2, ↓reduceIte]; grind
      · have hlt : ¬(k < H) := by omega
        have hle : ¬(k + c ≤ 2 * H) := by omega
        have hk1 : ¬(k ≤ 2 * H - c) := by omega
        by_cases hk2 : k ≤ H
        · have : k = H := by omega
          subst this
          simp only [hch, h1, h2, hlt, hle, hk1, hk2, ↓reduceIte]; grind
        · simp only [hch, h1, h2, hlt, hle, hk1, hk2, ↓reduceIte]; grind

private theorem prefixClosed_end (H c : Nat) (hc : c < 2 * H) :
    prefixClosed H c (2 * H) = exactFormula H c := by
  unfold prefixClosed exactFormula
  by_cases hch : c ≤ H
  · by_cases h0 : c = 0
    · subst h0
      have h2H : ¬(2 * H ≤ H) := by omega
      have hle : 2 * H ≤ 2 * H - 0 := by omega
      simp only [hch, h2H, hle, ↓reduceIte]; grind
    · have h2H : ¬(2 * H ≤ H) := by omega
      have hle : ¬(2 * H ≤ 2 * H - c) := by omega
      simp only [hch, h2H, hle, ↓reduceIte]; grind
  · have h1 : ¬(2 * H ≤ 2 * H - c) := by omega
    have h2 : ¬(2 * H ≤ H) := by omega
    simp only [hch, h1, h2, ↓reduceIte]; grind

/-- **THEOREM 2 (EXACT ALL-`n` SYMBOLIC ARX COUPLED-CARRY ZERO-CROSSING THEOREM):** -/
theorem arx_coupled_carry_exact_all_n (H c : Nat) (hc : c < 2 * H) :
    corrSum H c = exactFormula H c := by
  have hstep : ∀ k, k ≤ 2 * H →
      (List.range k).foldl (fun acc x =>
        acc + (List.range (2 * H)).foldl (fun acc2 y => acc2 + halfSign H x * carrySign (2 * H) x y c) 0) 0 =
      (List.range k).foldl (fun acc x => acc + halfSign H x * rowCarrySum H x c) 0 := by
    intro k hk
    induction k with
    | zero => simp
    | succ k ih =>
      rw [range_foldl_step, range_foldl_step, ih (by omega)]
      rw [foldl_mul_left, inner_row_eq H k c (by omega) hc]
  have hsum : ∀ k, k ≤ 2 * H →
      (List.range k).foldl (fun acc x => acc + halfSign H x * rowCarrySum H x c) 0 =
      prefixClosed H c k := by
    intro k hk
    induction k with
    | zero =>
      simp only [List.range_zero, List.foldl_nil, prefixClosed]
      split <;> split <;> grind
    | succ k ih =>
      rw [range_foldl_step, ih (by omega), prefixClosed_step H c k hc hk]
  unfold corrSum
  rw [hstep (2 * H) (Nat.le_refl _), hsum (2 * H) (Nat.le_refl _), prefixClosed_end H c hc]

end ARXCoupledCarry

#print axioms sha2_4step_wfree_peel_exact
#print axioms arx_coupled_carry_exact_all_n
#print axioms zero_crossing_at_half
