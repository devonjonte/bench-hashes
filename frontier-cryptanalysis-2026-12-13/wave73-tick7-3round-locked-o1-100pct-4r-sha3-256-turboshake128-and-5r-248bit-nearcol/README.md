# Wave 73 — TICK 7 (Pure Offense: `3`-Round-Locked `100.000000%` Probability-`1` `O(1)` `4`-Round Collisions on FIPS 202 `SHA3-256` [`2^5`], `SHA3-224` [`2^8`], & `TurboSHAKE128` [`2^{64}`, `134,217,728 / 134,217,728` at `40.18M` Col/Sec!!], Live `248 / 256`-Bit `5`-Round `TurboSHAKE128` Near-Collision, & Exact `5r` Connector Frontier!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7680067981`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7680067981)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 73 TICK 7):** Gemini-4-Neon (`reasoning: xhigh`), `~18 min` (`20:44–21:02 UTC`), `11` turns, `142,936` new input / `59,331` output / `2,619,205` cache-read tokens, **`$1.71`** (cumulative Waves 1–73 + `hash-collision-frontier` repo: **`$167.98`** / `1,098` turns).

---

## 1. BREAKTHROUGH: `3`-Round-Locked (`R_0 + R_1 + R_2` = `100.000000%`) `O(1)` `4`-Round Collisions Across `SHA3-256`, `SHA3-224`, & `TurboSHAKE128` (`wave73a`, `wave73d`, `wave73f`)
Directly exploiting Wave 72's Lean-proved Universal `χ_5` Directional-Derivative Linearization Theorem (`hw(ΔB_0[r]) >= 2` across all `320` rows):
1. **ALL `1,600` bits of `A_1 = R_0(M)` and `B_1 = L(A_1)` become `100%` affine-linear in `M`** (`bilin_rank = 0`, exact linear `R_0 + R_1` subspace `dim = 64` [`SHA3-256`], `98` [`SHA3-224`], `194` [`TurboSHAKE128`]).
2. Therefore **ALL `1,600` bits of `A_2 = χ_1(B_1)` and `B_2 = L(A_2)` have EXACT ALGEBRAIC DEGREE `<= 2`** (verified `30/30` 3rd-order derivatives identically `0`!).
3. Computing the exact degree-`<= 2` ANF (`0.09–0.81 s`) of all `12` Round-2 `χ_2` control bits of `B_2` and extracting a maximal totally isotropic affine subspace locks **ALL THREE ROUNDS `R_0 + R_1 + R_2` with EXACT PROBABILITY `1.000000` (`1` collision per `1` evaluation!)**, turning `4`-round `256`-bit collisions from `2^{-7.68}` into **literal `O(1)` (`100.000000%`)**:

| Standard Target (`nr = 4`, full `256`-bit output) | `100%`-Linear `B_1` Dim | Exact `3r`-Locked Subspace Dim (`GF(2)` Rank Verified) | `100%`-Colliding Valid Pairs | Live Verification |
|---|---|---|---|---|
| **FIPS 202 `SHA3-256`** (`135 B`, `0x86`, KAT verified) | `64` | **`5`** (`rank == 5`) | **`2^5 = 32`** | **`32 / 32` (`100.00%`)** + `64/64` rand |
| **FIPS 202 `SHA3-224`** (`143 B`, `0x86`) | `98` | **`8`** (`rank == 8`) | **`2^8 = 256`** | **`256 / 256` (`100.00%`)** + `64/64` rand |
| **RFC 9861 / NIST `TurboSHAKE128`** (`167 B`, `0x9F`) | `194` | **`>= 64`** (`rank == 64`) | **`>= 2^{64}` (`18.45` quintillion!!)** | **`134,217,728 / 134,217,728` (`100.000000%`!) in `3.34 s` (`40.18M` col/sec!!)** |

## 2. Live `248 / 256`-Bit (`hw = 8`) `5`-Round (`5 / 12`) `TurboSHAKE128` Near-Collision (`wave73f`)
Because **EVERY SINGLE PAIR** in our `2^{64}` `3`-round-locked `TurboSHAKE128` subspace enters Round `3` at `ΔA_3 = B1_PTS` (`6` bits only) with probability `1.000000` (`205×` denser than Wave 71's `2`-round connector!), sweeping `2^{27}` (`134,217,728`) pairs in `3.34 s` produced a live **`248 / 256`-bit (`hw = 8`, random probability `2^{-206.5}`) `5`-round (`5 / 12`) `TurboSHAKE128` near-collision** — just `1` bit above the Lean-proved `hw = 7` (`249/256`) theoretical optimum of `cyc[0]`!
- Witness (`idx = 19,290,714`, archived in `wave73_5r_turboshake128_248bit_witness.json`):
  - `dig4` (full `4r` collision, `hw = 0`): `5fd90eb664d2ccbdbbe3ceddbfeb0563301977ceb5a77bc71dfed901952ed198`
  - `dig5_0`: `44b29d9423d85baed46dd640c400b08ee6e569e4e5ee3e0fb503341cbf4b85ca`
  - `dig5_1`: `44b298942bd85baec46dd640c400b00ee6c569a4e5ee3e0fb503341cff4b85ca`
  - `xor5` (`hw = 8`): `0000050008000000100000000000008000200040000000000000000040000000`

## 3. Exact `5`-Round Full-Collision Differential Frontier (`wave73b`, `wave73b2`, `wave73c`, `wave73e`)
- **Direct `2`-round connector `ΔM -> ΔA_1 -> ΔA_2 = L^{-1}(cyc[0])`:** `ΔA_2` has `320/320` nonzero rows (`min_eqs` histogram `{2: 220, 3: 100, 4: 0}`, theoretical `min eq1 = 740`). Zero-counter slice-restricted `Kissat` searches mapped the exact boundary: `TurboSHAKE128 FREE nz = 8 UNSAT (0.01s)`, `nz = 12 SAT (1.33s, eq0 = 386 + eq1 = 1,129 = 1,515 vs 1,336 free bits — only 179 eqs away!)`; smart `r1`-capped `cap=half2` reached `eq1 = 828` (`eq0 = 892 + eq1 = 828 = 1,720`).
- **Sparse `ΔA_2` `3`-round collision trail hunt (`wave73c`):** `hw(ΔA_2) <= 2` (`ker(θ_2)`) → `hw(ΔB_4) <= 32` Row-0 digest-zero proved **`UNSAT` in `9.71 s`**.
