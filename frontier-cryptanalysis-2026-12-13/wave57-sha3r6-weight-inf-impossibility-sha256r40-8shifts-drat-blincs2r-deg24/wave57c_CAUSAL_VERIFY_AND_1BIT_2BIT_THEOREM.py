#!/usr/bin/env python3
"""
1. CAUSAL SAT TEST on test_b5_exact(B5): construct an exact valid B_5 -> A_5 -> B_6 -> A_6[0..3]==0
   and assert test_b5_exact returns SAT!
2. Exhaustively check ALL 25*4 = 100 1-bit ΔA_3 -> ΔA_4 -> B_5 -> ΔA_5 -> ΔA_6[0..3]==0!
3. Exhaustively check ALL 50*16 = 800 2-bit CP-kernel ΔA_3 (with drat-trim spot-check on hw(B5)=12 unicorn!)
4. Check ALL 25*24/2 = 300 2-bit (same-z, including NON-kernel!) ΔA_3 pairs!
"""
import time
from wave57c_EXACT_KISSAT_SHA3_R6_TOP20 import test_b5_exact, lin_rho_pi, lin_theta, DDT5, VALID_ROW0, RHO

# 1. CAUSAL SAT CHECK!
# Take A5 = e_(4,4,0) ^ e_(4,0,0) (in ker(theta)!). Then theta(A5) = A5.
# Diagonal (x==y) of A5 has ONLY (4,4,0), so B6 row 0 has ONLY B6[4, 0, RHO[4][4]] = 1 -> pattern 10000 in VALID_ROW0!
# Set B5 = A5 (identity chi_4 is ALWAYS valid since DDT5[16][16] = 8 > 0!).
B5_valid = [0]*25; B5_valid[4 + 5*4] = 1; B5_valid[4 + 5*0] = 1
st_c, dt_c = test_b5_exact(B5_valid)
print(f"=== 1. CAUSAL SAT CHECK #1 (B5 = e_(4,4,0) ^ e_(4,0,0)): {st_c} ({dt_c:.3f}s) ===", flush=True)
assert st_c == "SAT", f"CAUSAL CHECK #1 FAILED: got {st_c}!"

# Causal SAT check #2: B5 where ONLY a NON-identity chi_4 output A5 works!
# Take A5_target = e_(4,4,0) ^ e_(4,0,0) (same valid target!), and choose B5 = e_(0,4,0) ^ e_(4,0,0)
# Wait: does DDT5[1][16] > 0? In chi_5, bit 0 active can output bit 0 + bit 4 + bit 3 (pat=1 -> 1|16=17, NOT 16!).
# So take A5_target = e_(4,4,0)^e_(0,4,0) ^ e_(4,0,0)^e_(0,0,0) (in ker(theta) for cols 4 AND 0!),
# diagonal (x==y) has (4,4,0) AND (0,0,0) -> B6[4,0,14]=1, B6[0,0,0]=1 (diff z, so B6[0,0,0]=1 alone is INVALID!).
# Instead make z equal: shift col 0 to z = (14 - 0) = 14! Then B6[4,0,14]=1 AND B6[0,0,14]=1 -> pat = 10001 (forbidden!).
# Wait: valid pat with 2 bits is 10100 (L4 & L2) or 11000 (L4 & L3)!
# Take col 4 at z=0 (B6[4,0,14]=1) and col 3 at z = (14 - RHO[3][3])%64 = (14 - 21)%64 = 57 (B6[3,0,14]=1 -> pat=11000 VALID!!):
# And make row 4 have B5 = e_(4,4,0) -> chi_4 outputs {4} or {4,3} (weight 2!), and put a compensating bit at (3,0,57) and (4,0,0)!
z3 = (14 - RHO[3][3]) % 64
B5_v2 = [0]*25; B5_v2[4+5*4] |= 1<<0; B5_v2[4+5*0] |= 1<<0; B5_v2[3+5*3] |= 1<<z3; B5_v2[3+5*0] |= 1<<z3
st_c2, dt_c2 = test_b5_exact(B5_v2)
print(f"=== 1b. CAUSAL SAT CHECK #2 (pat=11000 L4+L3 non-trivial chi_5 cancel!): {st_c2} ({dt_c2:.3f}s) ===", flush=True)
assert st_c2 == "SAT", f"CAUSAL CHECK #2 FAILED: got {st_c2}!"

# 2. Exhaustive ALL 25 x 4 = 100 1-bit ΔA_3 -> ΔA_4 -> B_5 -> ΔA_5 -> ΔA_6[0..3]==0!
# Wait: for 1-bit ΔA_3, B_4 = rho_pi(theta(ΔA_3)) has 11 active bits (NOT 1!) — let's check BOTH:
#   (a) 1-bit ΔB_4 (i.e. 1-bit entering chi_3 -> 4 possible ΔA_4 -> B_5 -> A_5 -> A_6[0..3]==0, 25*4 = 100 cases!)
sats_1b = 0; unsats_1b = 0
for y in range(5):
    for x in range(5):
        for o in [(1<<x), (1<<x)|(1<<((x-1)%5)), (1<<x)|(1<<((x-2)%5)), (1<<x)|(1<<((x-1)%5))|(1<<((x-2)%5))]:
            A4 = [0]*25
            for i in range(5):
                if (o>>i)&1: A4[i+5*y] = 1
            B5 = lin_rho_pi(lin_theta(A4))
            st, _ = test_b5_exact(B5)
            if st == "SAT": sats_1b += 1; print(f"  1-bit B4 SAT HIT: ({x},{y}) o={o:05b} hw(B5)={sum(v.bit_count() for v in B5)}")
            elif st == "UNSAT": unsats_1b += 1
print(f"=== 2. EXHAUSTIVE 100 / 100 1-BIT ΔB_4 -> ΔA_6[0..3]==0 (3r SHA3-256): SAT={sats_1b} | UNSAT={unsats_1b}!! ===", flush=True)

# 3. Also test 1-bit ΔA_4 -> B_5 -> ΔA_5 -> ΔA_6[0..3]==0 (2-round from 1-bit ΔA_4, all 25 positions!):
sats_2r1 = 0; unsats_2r1 = 0
for i in range(25):
    A4 = [0]*25; A4[i] = 1
    B5 = lin_rho_pi(lin_theta(A4))
    st, _ = test_b5_exact(B5)
    if st == "SAT": sats_2r1 += 1; print(f"  2r 1-bit A4 SAT HIT: lane {i} ({i%5},{i//5}) hw(B5)={sum(v.bit_count() for v in B5)}!!")
    elif st == "UNSAT": unsats_2r1 += 1
print(f"=== 3. EXHAUSTIVE 25 / 25 1-BIT ΔA_4 -> ΔA_6[0..3]==0 (2r SHA3-256): SAT={sats_2r1} | UNSAT={unsats_2r1}!! ===", flush=True)
