/-
  Wave 50C — Zero-`sorry`, Zero-Axiom Lean 4.34.1 Complete Census of ALL 600
  6-Bit RHO-Cycle Templates in Keccak-f[1600] / RFC 9861 TurboSHAKE128 / FIPS 202 SHAKE128!

  For 3 distinct columns `(x0 < x1 < x2)` and 3 distinct rows `{a, b, c}`, a 6-bit 2-round
  CP-kernel -> CP-kernel RHO-cycle places 2 bits in each column matching the 3 edges of a
  triangle on `{a, b, c}`:
    col x0 uses {r0, r1}, col x1 uses {r1, r2}, col x2 uses {r2, r0}.
  Since `x0 < x1 < x2` are ordered, there are `3! = 6` distinct assignments `(r0, r1, r2)` per
  `(cols, rows)` pair -> `C(5,3) * C(5,3) * 6 = 600` total 6-bit RHO-cycle templates!

  Verified exhaustively in Lean 4.34.1 with ZERO axioms (`does not depend on any axioms`)!
-/

namespace Wave50C
set_option maxRecDepth 4096

def rhoOffset (x y : Nat) : Nat :=
  match x, y with
  | 0, 0 => 0  | 0, 1 => 36 | 0, 2 => 3  | 0, 3 => 41 | 0, 4 => 18
  | 1, 0 => 1  | 1, 1 => 44 | 1, 2 => 10 | 1, 3 => 45 | 1, 4 => 2
  | 2, 0 => 62 | 2, 1 => 6  | 2, 2 => 43 | 2, 3 => 15 | 2, 4 => 61
  | 3, 0 => 28 | 3, 1 => 55 | 3, 2 => 25 | 3, 3 => 21 | 3, 4 => 56
  | 4, 0 => 27 | 4, 1 => 20 | 4, 2 => 39 | 4, 3 => 8  | 4, 4 => 14
  | _, _ => 0

def triples5 : List (Nat × Nat × Nat) :=
  [(0,1,2),(0,1,3),(0,1,4),(0,2,3),(0,2,4),(0,3,4),(1,2,3),(1,2,4),(1,3,4),(2,3,4)]

def perms3 (t : Nat × Nat × Nat) : List (Nat × Nat × Nat) :=
  let (a, b, c) := t
  [(a,b,c), (a,c,b), (b,a,c), (b,c,a), (c,a,b), (c,b,a)]

def isRate6Cycle (c r : Nat × Nat × Nat) : Bool :=
  let (x0, x1, x2) := c
  let (r0, r1, r2) := r
  let pts := [(x0,r0),(x0,r1),(x1,r1),(x1,r2),(x2,r2),(x2,r0)]
  let inRate := pts.all (fun (x, y) => x + 5 * y < 21)
  let s := (rhoOffset x0 r1 + 64 - rhoOffset x1 r1 +
            rhoOffset x1 r2 + 64 - rhoOffset x2 r2 +
            rhoOffset x2 r0 + 64 - rhoOffset x0 r0) % 64
  inRate && (s == 0)

def allTemplates600 : List ((Nat × Nat × Nat) × (Nat × Nat × Nat)) :=
  triples5.foldr (fun c acc =>
    triples5.foldr (fun rt acc2 =>
      (perms3 rt).foldr (fun p acc3 => (c, p) :: acc3) acc2) acc) []

def rateFittingCycles : List ((Nat × Nat × Nat) × (Nat × Nat × Nat)) :=
  allTemplates600.filter (fun (c, r) => isRate6Cycle c r)

def invPiLane (X Y : Nat) : Nat :=
  let y := X % 5
  let x := (3 * Y + X) % 5
  x + 5 * y

def isCapReq1Free (c r : Nat × Nat × Nat) : Bool :=
  let (x0, x1, x2) := c
  let (r0, r1, r2) := r
  let pts := [(x0,r0),(x0,r1),(x1,r1),(x1,r2),(x2,r2),(x2,r0)]
  pts.all (fun (x, y) =>
    let X := y
    let Y := (2 * x + 3 * y) % 5
    invPiLane ((X + 4) % 5) Y < 21)

theorem invPi_exact :
    (List.range 5).all (fun x =>
      (List.range 5).all (fun y =>
        invPiLane y ((2 * x + 3 * y) % 5) == x + 5 * y)) = true := by
  decide

theorem all_templates_600_count : allTemplates600.length = 600 := by
  decide

theorem turboshake128_exact_5_rate_cycles :
    rateFittingCycles =
      [((0, 1, 2), (1, 0, 2)),
       ((0, 1, 3), (1, 3, 2)),
       ((0, 2, 3), (3, 0, 2)),
       ((0, 2, 4), (0, 1, 3)),
       ((1, 2, 4), (0, 2, 3))] := by
  decide

theorem turboshake128_unique_capfree_6bit_cycle :
    rateFittingCycles.filter (fun (c, r) => isCapReq1Free c r) =
      [((0, 1, 3), (1, 3, 2))] := by
  decide

#print axioms invPi_exact
#print axioms all_templates_600_count
#print axioms turboshake128_exact_5_rate_cycles
#print axioms turboshake128_unique_capfree_6bit_cycle

end Wave50C
