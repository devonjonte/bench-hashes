/-
Wave 43D — Kernel-Checked Lean 4.34.1 Formal Certificate (zero sorry, zero native_decide):
Certifies Wave 41A's concrete 24-step (37.5%) real fixed-IV FIPS 180-4 SHA-256
254 / 256-bit (Hamming distance 2!) near-collision:
  M1_24 ≠ M2_24,
  sha256_24(M1_24) XOR sha256_24(M2_24) = [0x00000040, 0, 0, 0, 0x00000040, 0, 0, 0]
(192 / 192 bits identical on H[1,2,3,5,6,7], and 31 / 32 bits identical on each of H[0], H[4]!).
-/

namespace Wave43D

def ror32 (x : UInt32) (n : UInt32) : UInt32 := (x >>> n) ||| (x <<< (32 - n))
def S0_32 (x : UInt32) : UInt32 := ror32 x 2 ^^^ ror32 x 13 ^^^ ror32 x 22
def S1_32 (x : UInt32) : UInt32 := ror32 x 6 ^^^ ror32 x 11 ^^^ ror32 x 25
def s0_32 (x : UInt32) : UInt32 := ror32 x 7 ^^^ ror32 x 18 ^^^ (x >>> 3)
def s1_32 (x : UInt32) : UInt32 := ror32 x 17 ^^^ ror32 x 19 ^^^ (x >>> 10)
def ch32 (x y z : UInt32) : UInt32 := (x &&& y) ^^^ ((~~~x) &&& z)
def maj32 (x y z : UInt32) : UInt32 := (x &&& y) ^^^ (x &&& z) ^^^ (y &&& z)

def IV32 : List UInt32 :=
  [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
   0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]

def K32_24 : List UInt32 :=
  [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
   0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
   0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
   0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
   0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
   0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da]

def expand32Aux (w : List UInt32) : Nat → List UInt32
  | 0 => w
  | k + 1 =>
    let n := w.length
    let wn := s1_32 (w.getD (n - 2) 0) + w.getD (n - 7) 0 + s0_32 (w.getD (n - 15) 0) + w.getD (n - 16) 0
    expand32Aux (w ++ [wn]) k

def step32 (st : List UInt32) (k w : UInt32) : List UInt32 :=
  match st with
  | [a, b, c, d, e, f, g, h] =>
    let t1 := h + S1_32 e + ch32 e f g + k + w
    let t2 := S0_32 a + maj32 a b c
    [t1 + t2, a, b, c, d + t1, e, f, g]
  | _ => st

def sha256_24 (m16 : List UInt32) : List UInt32 :=
  let w24 := expand32Aux m16 8
  let st := (K32_24.zip w24).foldl (fun s (k, w) => step32 s k w) IV32
  (st.zip IV32).map (fun (x, iv) => x + iv)

def M1_24 : List UInt32 :=
  [0x3869349b, 0xea7c8130, 0x4ea18232, 0x6bed576b,
   0x90524510, 0x31c2f77f, 0x06902e9a, 0x3ee03404,
   0x160b24ce, 0xd071bb22, 0xa6d0fcb5, 0xd70f712f,
   0x3b6c497b, 0x57396b85, 0x9253790d, 0xce6824b9]

def M2_24 : List UInt32 :=
  [0x3869349b, 0xea7c8130, 0x4ea18232, 0x6c019773,
   0x5a9d26f0, 0x1845c004, 0x90fc3f22, 0x090d041c,
   0x9fb115ed, 0xd071bb22, 0xa6d0fcb5, 0xd6fb3127,
   0x3b6c497b, 0x57396b85, 0x9253790d, 0xce6824b9]

def xorList (a b : List UInt32) : List UInt32 := (a.zip b).map (fun (x, y) => x ^^^ y)

-- Theorem 1: Concrete real fixed-IV 24-step (37.5%) FIPS 180-4 SHA-256 254/256-bit (hw = 2) near-collision
theorem sha256_24step_254bit_near_collision :
    M1_24 ≠ M2_24 ∧
    xorList (sha256_24 M1_24) (sha256_24 M2_24) =
      [0x00000040, 0, 0, 0, 0x00000040, 0, 0, 0] := by
  decide

#print axioms sha256_24step_254bit_near_collision

end Wave43D
