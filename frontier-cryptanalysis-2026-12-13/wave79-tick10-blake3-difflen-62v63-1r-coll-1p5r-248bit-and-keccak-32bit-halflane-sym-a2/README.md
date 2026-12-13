# Wave 79 — TICK 10 (Pure Offense: `BLAKE3` Different-Length `v[14]` `62` B vs `63` B `O(1)` `1.0r` Real Fixed-IV Full `512/512`-Bit Collision [`98.7M` Col/s] + Live `248/256`-Bit `1.5r` Near-Collision, & `1`-Block `TurboSHAKE128` `100%` `32`-Bit Half-Lane Symmetric `A_2` Witness!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7682855946`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7682855946)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 79 TICK 10):** Gemini-4-Neon (`reasoning: xhigh`), `~11 min` (`23:43–23:54 UTC`), `4` turns, `35,558` new input / `32,196` output / `2,500,149` cache-read tokens, **`$0.96`** (cumulative Waves 1–79 + `hash-collision-frontier` repo: **`$180.84`** / `1,195` turns).

---

## 1. Official Real Fixed-IV `BLAKE3` Different-Length `v[14]` (`62` B vs `63` B) Collision & `+40`-Bit `1.5r` Near-Collision Record (`wave79a`, `wave79c`)
Directly testing `@0xplemonade`'s `v[14] = block_len` (`LEN_A != LEN_B`) escape hatch with strict official `BLAKE3` byte-length zero-padding (`counter=0, flags=11`, official `B3_IV`):
- **Closed-form `O(1)` `1.0`-round (`2` half-rounds) REAL FIXED-IV full `512/512`-bit official `BLAKE3` collision (`62` B vs `63` B):** Setting `(B3_IV[2] + B3_IV[6] + mA[4]) & 1 == 0`, `mB[4] = mA[4] + 1`, `mB[5] = mA[5] - 1` cancels `Δv_0[14] = 62 ^ 63 = 1` inside `R0_Col` `G(2,6,10,14)` to **`Δst == 0` on all `512/512` bits**, and since neither `m[4]` nor `m[5]` enters `R0_Diag`, **ALL `33,554,432 / 33,554,432` (`100.000000%`) swept pairs collide bit-exact at `1.0` round in `0.34 s` (`98.7M` collisions/sec!)**.
- **Simultaneous live `248 / 256`-bit (`hw = 8`, random prob `2^{-206.5}`) `1.5`-round REAL FIXED-IV official `BLAKE3` near-collision** (`6 / 8` folded words identically zero, smashing Wave 41's `208/256`-bit `1.5r` record by **`+40` full bits!**; archived in `wave79_blake3_62v63_1r_coll_1p5r_248bit_witness.json`):
  - `1.0r` digest (`hw = 0`): `f42bf58907de03c1fea3569edfe67a1d36812d6deddcb56fba0d2008fcda48ac`
  - `1.5r` folded XOR (`hw = 8`, `248 / 256` match!): `00000000000000000000000001010200000000000000000000000000c1020100`
  - `2.0r` best in same sweep: `180 / 256` matching bits (`hw = 76`).
- **Exact `xdp^+` lower bounds with arbitrary `7`-bit `Δv_0[14] ∈ {1..127}` (`wave79c`):**
  - `1.5r FOLD256`: **`W <= 12 UNSAT` (`11.29 s`)** (`62v63B FULL512 {m4,m5,m13}` concrete `BitCNF` `UNSAT` in `0.71 s`).
  - `2.0r FOLD256`: **`TOTAL W <= 12 UNSAT` (`11.62 s`)**, `free_r0 W(R1) <= 4 UNSAT` (`3.03 s`).

## 2. Keccak `32`-Bit Half-Lane Symmetric Internal-Differential Analysis (`wave79b`, `wave79d`)
Exploiting `θ, ρ, π, χ` commuting identically with `S(A)[x][y] = rol64(A[x][y], 32)` (only `ι` breaks symmetry in `A[0][0]` by `RC[ir]`: `1, 3, 5, 1, 5, 2, 3` asymmetric bit-pairs at `ir = 0..6`):
- **`1`-block `100%` symmetry after `R = 1`:** **`UNSAT`** in `0.10 s` (`SHA3-256`) and `0.11 s` (`TurboSHAKE128`).
- **`1`-block `100%` `32`-bit half-lane symmetry after `R = 2` (`sym_diff(A_2) == 0`) on real `167`-byte `TurboSHAKE128` (`0x9F`):** **`SAT` in `17.11 s`!** (Archived in `wave79d_turboshake_sym_a2_witness.json`: annihilates BOTH `RC[0]` and `RC[1]` across all `25/25` lanes, yielding `dig_asym(R = 1..6) = [47, 0, 5, 18, 67, 57]` — `110 / 128` symmetric half-lane digest pairs surviving through `4` full rounds!)
- **Exact impossibility of `sym_diff(A_2) == 0` with symmetric `R = 3` or `R = 4` digest:** `SYM A_2 + DIG_SYM R=3` **`UNSAT in 0.04 s`** (`RC[2]` injects exactly `5` asymmetric bits into `A_3[0][0]`), and `SYM A_2 + DIG_SYM R=4` **`UNSAT in 0.06 s`** (`RC[3]` has only `1` asymmetric bit in `A_4[0][0]`, cannot cancel `θ_3` spread to `A_4[1..3][0]`)!
