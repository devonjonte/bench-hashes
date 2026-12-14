# Wave 91 (TICK 16 — Pure Offense): Real `135`-Byte FIPS 202 `SHA3-256` Shatters the `107`-Bit Phase Transition (`2^5 → 2^{31}` Prob-`1` `4r` Collisions, `1.07B` in `19.24 s` = `55.81M` col/s, & Exact `cyc[0]` Floor `249/256`-Bit `5r` Near-Collision!) + `SHA-256` `dW[8]` `hw = 0, 1` Discovery

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7687501030`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7687501030)
- **Spend delta:** `$1.00` / `6` turns (Cumulative Waves 1–91 + public repo: `$212.19` / `1,429` turns)
- **Compute host:** `x86-workhorse` (64-thread Zen-4, `kissat`, GCC `-O3 -fopenmp`)

## 1. Headline Breakthroughs

1. **Real `135`-Byte NIST Standard FIPS 202 `SHA3-256` Shatters the `107`-Bit `Q_2` Phase Transition (`+26`-Bit / `67,108,864×` Leap: `2^5 → 2^{31}` Prob-`1.000000` `O(1)` `4r` Collisions!) (`wave91a`–`91b`):**
   - While pure `320/320` `DDT == 4` on `SHA3-256` (`1,080` free bits) hit an exact `0.14 s` `UNSAT` boundary (Wave 86), allowing a hybrid budget of **`max_ddt2 <= 42`** (`actual_ddt2 = 40` rows of `DDT == 2`, `280` rows of `DDT == 4`, `SAT` in **`1.66 s`**!) lifted `SHA3-256`'s `100%`-affine `B_1` subspace from `linB1_dim = 64` to **`148`** (`+84` bits!), smashing straight through the `107`-bit `Q_2` linearization phase transition!
   - Incremental bilinear nullspace projection extracted an exact **`31`-dimensional (`2^{31} = 2,147,483,648` pairs!) `3`-round-locked prob-`1.000000` `O(1)` `4`-round full `256/256`-bit FIPS 202 `SHA3-256` collision subspace** (up from `2^5 = 32` pairs in Wave 74!).

2. **`1,073,741,824 / 1,073,741,824` (`100.000000%`!) Full `4`-Round FIPS 202 `SHA3-256` Collisions in `19.24 s` (`55.81M` col/s) + World-Record Exact `cyc[0]`-Floor `249 / 256`-Bit (`hw = 7`, `2^{-212.38}`) `5`-Round FIPS 202 `SHA3-256` Near-Collision (`wave91b`):**
   - Gray-code sweeping `2^{30} = 1,073,741,824` pairs across 64 threads produced **`1,073,741,824 / 1,073,741,824` (`100.000000%`!)** full `256/256`-bit `4`-round FIPS 202 `SHA3-256` collisions in `19.24 s` (**`55.81 million` collisions/sec** — `167×` faster than our Wave 71 `334,714` col/s record!) AND hit the **EXACT `Sha3R6.lean` theoretical `cyc[0]` floor `hw(ΔD_5) == 7` (`249 / 256` matching bits, random prob `2^{-212.38}`, beating our Wave 71 `244/256` `5r` `SHA3-256` record by `+5` full bits!!)** simultaneously with a full `4`-round collision:
     - `H4     = 9a5b20e9425dbff04a2556677ea3f727d9b2c6aeeec8dc883a42a481c7cd6019` (`256/256` identical!)
     - `H5(M1) = 92ef64ac73d0e43ed47eb9ddb690d04659fcccaf6359bd032dcd0279ad380a6f`
     - `H5(M2) = 92ef61ac7bd0e43ec47eb9ddb690d0c659dcccaf6359bd032dcd0279ed380a6f`
     - `XOR5   = 0000050008000000100000000000008000200000000000000000000040000000` (`hw = 7`!)
   - Independently verified alongside official FIPS 202 `SHA3-256("")` against `hashlib.sha3_256`.

3. **`SHA-256` Step-8 `dW[8] == 0` & `hw(dW[8]) == 1` (`dW[8] = 0x00010000`) Feasibility Discovery (`wave91a`):**
   - Proved via `Kissat` that even on our Wave 89 workhorse `DELTA = 0x02880100`, Step 8 admits both **`dW[8] == 0`** (`SAT 0.01 s`, `E = 0x629bff88`) and **`dW[8] == 0x00010000` (`hw = 1`, `SAT 0.03 s`, `E = 0x2abfffc3`)** specifically when `(E & DELTA) == DELTA` (enabling carry runs in `E + DELTA` that cancel `ΔS1` against `ΔCh`), identifying the exact Step-7 state mask for future `34/64`-step (`53.1%`) `SHA-256` attacks!
