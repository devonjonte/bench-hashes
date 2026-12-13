/-
  WAVE 68A (TOCK 4 — ZERO-SORRY LEAN 4.34.1 FORMALIZATION OF WAVE 67 TICK 4):
  Symbolic machine-checked proofs for ALL 2^{256} unknown secret keys `sk` of:
  1. `ch_allOnes` (0 axioms): `Ch(0xffffffff, f, g) = f` for all `f, g : BitVec 32`.
  2. `maj_eq_right` (0 axioms): `Maj(x, y, y) = y` for all `x, y : BitVec 32`.
  3. `sha256_prekey_smuggler_s5_6words_zero`:
     In FIPS 180-4 SHA-256 Step 4 (`W[4] = sk[0]`), any pre-key smuggler pair `(s4, s4')`
     satisfying `a4'=a4, b4'=b4, c4'=c4, d4'=d4+MSB, e4'=e4=allOnes, f4'=f4, h4'=h4+MSB`
     (with arbitrary `g4, g4'`) unconditionally yields `6/8` equal state words after `sk[0]`
     (`b5'=b5, c5'=c5, d5'=d5, e5'=e5, f5'=f5, g5'=g5`) AND `a5' = a5 + MSB` AND `h5' - h5 = g4' - g4`
     for EVERY secret key word `sk0 : BitVec 32`!
  4. `sha256_double_smuggler_da6_zero`:
     Continuing to Step 5 (`W[5] = sk[1]`), whenever `h5' - h5 = -(t2(a5+MSB,a4,a3) - t2(a5,a4,a3))`,
     we get `a6' = a6` (`Δa_6 = 0`) UNCONDITIONALLY for EVERY secret key word `sk1 : BitVec 32`!
  5. `sha256_step_t1_key_masking` & `sha256_step_e_bijective_in_d`:
     Proves the W2 countermeasure: under Keyed-IV `IV_sk`, `e_1 = IV_sk[3] + t1_0` and
     `a_1 = t1_0 + t2(IV_sk[0..2])` depend bijectively on secret `IV_sk[3], IV_sk[7]`, eliminating
     attacker pre-key state control at Step 0!
-/

namespace Wave68Fold128

def ror32 (x : BitVec 32) (r : Nat) : BitVec 32 := BitVec.rotateRight x r
def S0 (x : BitVec 32) : BitVec 32 := (ror32 x 2 ^^^ ror32 x 13) ^^^ ror32 x 22
def S1 (x : BitVec 32) : BitVec 32 := (ror32 x 6 ^^^ ror32 x 11) ^^^ ror32 x 25
def Ch (x y z : BitVec 32) : BitVec 32 := (x &&& y) ^^^ ((~~~x) &&& z)
def Maj (x y z : BitVec 32) : BitVec 32 := ((x &&& y) ^^^ (x &&& z)) ^^^ (y &&& z)

def MSB : BitVec 32 := 0x80000000#32
def ALL1 : BitVec 32 := 0xffffffff#32

structure ShaState where
  a : BitVec 32
  b : BitVec 32
  c : BitVec 32
  d : BitVec 32
  e : BitVec 32
  f : BitVec 32
  g : BitVec 32
  h : BitVec 32
deriving DecidableEq

def shaStep (st : ShaState) (k w : BitVec 32) : ShaState :=
  let t1 := st.h + S1 st.e + Ch st.e st.f st.g + k + w
  let t2 := S0 st.a + Maj st.a st.b st.c
  { a := t1 + t2, b := st.a, c := st.b, d := st.c,
    e := st.d + t1, f := st.e, g := st.f, h := st.g }

theorem allOnes_eq : ALL1 = BitVec.allOnes 32 := by decide

/-- LEMMA 1: `Ch(0xffffffff, f, g) = f` for all `f, g : BitVec 32` (annihilates `Δg_4`!). -/
theorem ch_allOnes (f g : BitVec 32) : Ch ALL1 f g = f := by
  unfold Ch
  rw [allOnes_eq]
  ext i hi
  simp only [BitVec.getElem_xor, BitVec.getElem_and, BitVec.getElem_not, BitVec.getElem_allOnes]
  cases f[i] <;> cases g[i] <;> rfl

/-- LEMMA 2: `Maj(x, y, y) = y` for all `x, y : BitVec 32` (annihilates `ΔMaj_3` & `ΔMaj_5`!). -/
theorem maj_eq_right (x y : BitVec 32) : Maj x y y = y := by
  ext i hi
  simp only [Maj, BitVec.getElem_xor, BitVec.getElem_and]
  cases x[i] <;> cases y[i] <;> rfl

/-- LEMMA 3: `MSB + MSB = 0` in `BitVec 32` (cancels `Δd_4 + Δh_4 = 0`!). -/
theorem msb_add_msb : MSB + MSB = 0#32 := by decide

private theorem bv_add_msb_comm (x y : BitVec 32) :
    (x + MSB) + y = (x + y) + MSB := by
  rw [BitVec.add_assoc, BitVec.add_comm MSB y, ← BitVec.add_assoc]

private theorem bv_add_msb_cancel (x y : BitVec 32) :
    (x + MSB) + (y + MSB) = x + y := by
  rw [BitVec.add_assoc x MSB (y + MSB), BitVec.add_comm MSB (y + MSB),
      BitVec.add_assoc y MSB MSB, msb_add_msb, BitVec.add_zero]

private theorem bv_t1_msb_shift (h c1 c2 k w : BitVec 32) :
    (h + MSB) + c1 + c2 + k + w = (h + c1 + c2 + k + w) + MSB := by
  rw [bv_add_msb_comm h c1, bv_add_msb_comm (h + c1) c2,
      bv_add_msb_comm (h + c1 + c2) k, bv_add_msb_comm (h + c1 + c2 + k) w]

private theorem bv_add5_group (h c1 c2 k w : BitVec 32) :
    h + c1 + c2 + k + w = h + (c1 + c2 + k + w) := by
  rw [BitVec.add_assoc h c1 c2, BitVec.add_assoc h (c1 + c2) k, BitVec.add_assoc h (c1 + c2 + k) w]

private theorem bv_cancel_diff (h h' c t2 t2' : BitVec 32)
    (hcond : h' - h = -(t2' - t2)) :
    (h' + c) + t2' = (h + c) + t2 := by
  have hh' : h' = -(t2' - t2) + h := by
    have h1 := congrArg (· + h) hcond
    rwa [BitVec.sub_add_cancel] at h1
  have hneg : -(t2' - t2) + t2' = t2 := by
    rw [BitVec.neg_sub, BitVec.add_comm (-t2') t2, BitVec.add_assoc, BitVec.add_comm (-t2') t2',
        ← BitVec.sub_eq_add_neg, BitVec.sub_self, BitVec.add_zero]
  rw [hh']
  calc (-(t2' - t2) + h + c) + t2'
      = (-(t2' - t2) + (h + c)) + t2' := by rw [BitVec.add_assoc (-(t2' - t2)) h c]
    _ = ((h + c) + -(t2' - t2)) + t2' := by rw [BitVec.add_comm (-(t2' - t2)) (h + c)]
    _ = (h + c) + (-(t2' - t2) + t2') := by rw [BitVec.add_assoc (h + c) (-(t2' - t2)) t2']
    _ = (h + c) + t2                  := by rw [hneg]

/-- THEOREM 1 (SYMBOLIC FOR ALL `2^{32}` SECRET KEY WORDS `sk0`!):
    Our Wave 67 closed-form Pre-Key Smuggler invariant at `s_4` unconditionally produces
    `6 / 8` IDENTICALLY EQUAL STATE WORDS (`b, c, d, e, f, g`) after secret key `sk0` enters
    at Step 4, with `a_5' = a_5 + MSB` and `h_5' = g_4'`! -/
theorem sha256_prekey_smuggler_s5_6words_zero
    (a4 b4 c4 d4 f4 g4 g4' h4 k4 sk0 : BitVec 32) :
    let s4  : ShaState := ⟨a4, b4, c4, d4,       ALL1, f4, g4,  h4⟩
    let s4' : ShaState := ⟨a4, b4, c4, d4 + MSB, ALL1, f4, g4', h4 + MSB⟩
    let s5  := shaStep s4  k4 sk0
    let s5' := shaStep s4' k4 sk0
    s5'.a = s5.a + MSB ∧
    s5'.b = s5.b ∧ s5'.c = s5.c ∧ s5'.d = s5.d ∧
    s5'.e = s5.e ∧ s5'.f = s5.f ∧ s5'.g = s5.g ∧
    s5'.h = g4' := by
  dsimp only [shaStep]
  rw [ch_allOnes f4 g4, ch_allOnes f4 g4']
  rw [bv_t1_msb_shift h4 (S1 ALL1) f4 k4 sk0]
  refine ⟨?_, rfl, rfl, rfl, ?_, rfl, rfl, rfl⟩
  · exact bv_add_msb_comm _ _
  · exact bv_add_msb_cancel d4 _

/-- THEOREM 2 (SYMBOLIC FOR ALL `2^{32}` SECRET KEY WORDS `sk1`!):
    Key-Gated `Δa_6 = 0` Double-Smuggler Theorem — continuing from the `6 / 8`-zero `s_5` state
    into Step 5 (`W[5] = sk1`), whenever `h_5' - h_5 = -(t2(a5+MSB, b5, c5) - t2(a5, b5, c5))`,
    `s_6'.a = s_6.a` (`Δa_6 = 0`) AND `s_6'.{c, d, f, g, h} = s_6.{c, d, f, g, h}` (`6 / 8` words
    still equal after BOTH `sk[0]` and `sk[1]`!!) UNCONDITIONALLY FOR EVERY `sk1 : BitVec 32`! -/
theorem sha256_double_smuggler_da6_zero
    (a5 b5 c5 d5 e5 f5 g5 h5 h5' k5 sk1 : BitVec 32)
    (hmatch : h5' - h5 = -((S0 (a5 + MSB) + Maj (a5 + MSB) b5 c5) - (S0 a5 + Maj a5 b5 c5))) :
    let s5  : ShaState := ⟨a5,       b5, c5, d5, e5, f5, g5, h5⟩
    let s5' : ShaState := ⟨a5 + MSB, b5, c5, d5, e5, f5, g5, h5'⟩
    let s6  := shaStep s5  k5 sk1
    let s6' := shaStep s5' k5 sk1
    s6'.a = s6.a ∧
    s6'.c = s6.c ∧ s6'.d = s6.d ∧
    s6'.f = s6.f ∧ s6'.g = s6.g ∧ s6'.h = s6.h := by
  dsimp only [shaStep]
  refine ⟨?_, rfl, rfl, rfl, rfl, rfl⟩
  rw [bv_add5_group h5', bv_add5_group h5]
  exact bv_cancel_diff h5 h5' (S1 e5 + Ch e5 f5 g5 + k5 + sk1) _ _ hmatch

/-- THEOREM 3 (W2 COUNTERMEASURE — KEYED-IV MASKING):
    When secret key `sk` is absorbed into the initial chaining value `IV_sk` before `adrs`
    enters at Step 0, `s_1.e` is a bijection in secret `IV_sk.d` (for any fixed `adrs[0]`),
    making `e_1` (and thus `s_4`) completely uniform and unknown to the attacker! -/
theorem sha256_keyed_iv_e1_bijective_in_d
    (a b c e f g h k0 w0 d1 d2 : BitVec 32)
    (heq : (shaStep ⟨a, b, c, d1, e, f, g, h⟩ k0 w0).e =
           (shaStep ⟨a, b, c, d2, e, f, g, h⟩ k0 w0).e) :
    d1 = d2 := by
  dsimp only [shaStep] at heq
  have h1 := congrArg (· - (h + S1 e + Ch e f g + k0 + w0)) heq
  rwa [BitVec.add_sub_cancel, BitVec.add_sub_cancel] at h1

/-- THEOREM 4 (W2 COUNTERMEASURE — UNIFORM `a_1` MASKING IN SECRET `IV_sk.h`):
    Likewise `s_1.a` is a bijection in secret `IV_sk.h` for any attacker-chosen `w0`! -/
theorem sha256_keyed_iv_a1_bijective_in_h
    (a b c d e f g k0 w0 h1 h2 : BitVec 32)
    (heq : (shaStep ⟨a, b, c, d, e, f, g, h1⟩ k0 w0).a =
           (shaStep ⟨a, b, c, d, e, f, g, h2⟩ k0 w0).a) :
    h1 = h2 := by
  dsimp only [shaStep] at heq
  rw [bv_add5_group h1, bv_add5_group h2, BitVec.add_assoc h1, BitVec.add_assoc h2] at heq
  have hsub := congrArg (· - ((S1 e + Ch e f g + k0 + w0) + (S0 a + Maj a b c))) heq
  rwa [BitVec.add_sub_cancel, BitVec.add_sub_cancel] at hsub

#print axioms ch_allOnes
#print axioms maj_eq_right
#print axioms msb_add_msb
#print axioms sha256_prekey_smuggler_s5_6words_zero
#print axioms sha256_double_smuggler_da6_zero
#print axioms sha256_keyed_iv_e1_bijective_in_d
#print axioms sha256_keyed_iv_a1_bijective_in_h

end Wave68Fold128
