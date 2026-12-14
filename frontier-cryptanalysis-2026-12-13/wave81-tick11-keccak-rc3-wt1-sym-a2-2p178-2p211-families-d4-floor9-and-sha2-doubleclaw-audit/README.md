# Wave 81 (`TICK 11` — Pure Offense): Keccak `RC[3]` Weight-`1` Half-Lane Symmetry Discovery, `2^{178}` `TurboSHAKE128` & `~2^{211}` FIPS 202 `SHA3-256` `100%`-Sym `A_2` Families Hitting the Exact `digAsym(A_4) == 9` (`119/128`) Floor, `A_3` `Q`-Elimination, & Live `Sha2DoubleClaw` `dW[16..17]` Invariance Audit

- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7683415930`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7683415930)
- **Wave 81 spend delta:** **`$6.20` / `42` turns** (cumulative Waves 1–81 + public repo: **`$189.72` / `1,258` turns**)

---

## 1. Wave 81A & 81C — Keccak Half-Lane Symmetry: `RC[3]` Weight-`1` Discovery, `2^{178}` / `~2^{211}` `100%`-Sym `A_2` Families, & Exact `digAsym(A_4) == 9` Theoretical Floor!

### 1.1 Exact Round-Constant Half-Lane Asymmetry Census & Forward Propagation (`wave81a`)
- **`RC[3] = 0x80000000_80008000` has half-lane asymmetry Hamming weight `1`** (`bit 15` vs `bit 47` only!), matching `RC[0] = 0x00000000_00000001` (`bit 0` only).
- Forward propagation (`N = 4,096` random `100%`-symmetric states starting at `A_{start}`):

| `100%`-Sym Start | `R = 4` (`sum_H2(digAsym)`) | `R = 5` (`sum_H2(digAsym)`) | `R = 6` (`sum_H2(digAsym)`) |
|---|---|---|---|
| `A_2` (annihilates `RC[0..1]`) | **`20.00 / 128`** (`always0 = 99, always1 = 9`, floor = `9`!) | `126.59 / 128` (`biased = 19`) | `127.98 / 128` |
| **`A_3` (annihilates `RC[0..2]`)** | **`0.00 / 128`** (`always0 = 127, always1 = 1`) | **`4.00 / 128`** (`always0 = 119, always1 = 5` → `2^{66}` VOW!) | **`96.13 / 128`** (`always0 = 20, always1 = 5, biased = 41` → `2^{112}` VOW!) |
| **`A_4` (annihilates `RC[0..3]`)** | — | `0.00 / 128` (`always0 = 123, always1 = 5`) | **`19.00 / 128`** (`always0 = 100, always1 = 9` → `2^{73.5}` VOW!) |

### 1.2 Applying Wave 72 Universal `χ_5` Derivative Linearization to Internal Differentials (`M ^ rol32(M)`) (`wave81a3`, `wave81a4`, `wave81a5`, `wave81c`)
- **Pre-inverting `L_1^{-1}` algebraically (`800`-bit half-lane quotient)** reduces `100%`-symmetric `A_2` to a single `R_0` layer (`729` `dB_2` choices searched in `0.04 s`; optimal `dxs = (9, 17, 17)` drops `dA_1` to `99/160` nonzero rows):
  - **RFC 9861 `TurboSHAKE128` (`167` B + `0x9F`):** Solved `dA_0` in **`0.03 s`** (`570×` faster than Wave 79's `17.11 s` single SAT witness!) → **EXACT `178`-dimensional (`2^{178}`!!) purely affine-linear `100%`-symmetric `A_2` family** (`rank = 494`).
    - 64-core C Gray-code sweep (`2^{24} = 16,777,216` messages in **`0.27 s` = `62.1M` `A_2`-sym messages/s**): **`16,777,216 / 16,777,216` (`100.000000%`) `A_2`-symmetric**; hit the **exact theoretical floor `digAsym(A_4) == 9` (`119 / 128` symmetric digest bit-pairs, zeroing all `20 / 20` varying `4`-round asymmetry bits!) `14` times** (`14 / 2^{24} = 2^{-20.2}` vs exact theory `2^{-20.00}`, giving a **`~2^{158}` subspace of constant-asymmetry `4`-round digests**); witness `wave81c_turboshake128_win_d4.json` (`full_asym(1..6) = [429, 0, 5, 88, 380, 413]`, `dig_asym(1..6) = [69, 0, 5, 9, 69, 63]`; `best_d6 = 32` = `96/128` symmetric at `6/12` rounds!).
  - **FIPS 202 `SHA3-256` (`135` B + `0x86`):** First-ever `1`-block `100%`-symmetric `A_2` witness solved in **`0.83 s`** (`dig_asym(1..6) = [41, 0, 5, 13, 65, 59]`), lifting to a **`220`-dimensional `R_0` linear family (`~2^{211}` `100%`-sym `A_2` messages, `prob = 2^{-9}`)**.
    - 64-core C Gray-code sweep (`2^{29} = 536,870,912` messages in **`3.43 s` = `156.5M` evals/s**): **`1,041,152` live `100%`-sym `A_2` FIPS 202 `SHA3-256` messages** (`303,543` / s); hit the **EXACT theoretical floor `digAsym(A_4) == 9` (`119 / 128` symmetric!) `2` times** (`wave81c_sha3_256_floor_d4_9_witness.json`: `full_asym(1..6) = [256, 0, 5, 92, 403, 406]`, `dig_asym(1..6) = [41, 0, 5, 9, 73, 66]`; `best_d6 = 36` = `92/128` symmetric at `6` full rounds!).

### 1.3 Exact `100%`-Sym `A_3` (`RC[3]` Wt-`1`) Boundary & `Q`-Column Elimination (`wave81a4`, `wave81a10`)
- Exhaustive search over all `9^5 = 59,049` `dB_3` choices (`2.96 s`): exact global minimum `R_1 + B_3` linear cost is **`238` equations** (`r1_cost = 225, b3_cost = 13, nz_rows = 95/160` at `dxs_b3 = (1, 1, 9, 27, 1)`).
- Iterative `Q`-column Gaussian elimination (causally verified `0 / 1,600` bit mismatches against `k_round`) reduces `3`-round `1,600`-bit `TurboSHAKE128` `100%`-sym `A_3` to a **fully consistent `FES_DIM = 50` quadratic system** (`dw = 131, used_q = 102, q_eqs = 79`, `SPARE = +52`), and establishes the exact algebraic identity `nq - SPARE = 41 + 2 * n_hw0` (`225 - 184 = 41` excess over the pure-`GF(2)` `R_0` linear ceiling `184`!).

---

## 2. Wave 81B — Live `@0xplemonade` `Sha2DoubleClaw` Audit & `SHA-256` `24`–`27`-Step Single-LC Census

- **Live `Sha2DoubleClaw` (`sha2_double_claw_e567_neutral_absorb`) audit on official FIPS 180-4 `SHA-256` (`dW[9] = 0x80000000`, `hw(ΔE[9]) = 1` → `127 / 128` free neutral bits!):**
  - Across `1,000 / 1,000` random `(a0, e5', e6', e7'_neutral)` perturbations:
    - **`1,000 / 1,000`** bit-exact Step-`16` state invariance on BOTH lanes;
    - **`1,000 / 1,000`** exact `dW[9..15]` modular-difference invariance;
    - **`1 / 1,000` (`100%` INVARIANT!!)** exact modular-difference invariance of **BOTH `dW[16]` AND `dW[17]`** (because `W_L[0..8] == W_R[0..8]` cancels `W[0..2]` and `W[14..15]` are untouched!), while **`dW[18..23]`** vary across `998..1,000 / 1,000` values (quantifying the exact `W[18+]` schedule-expansion filter!).
- **Pure `SHA-256` message-schedule census (`wave81b4`, `nr = 24..27`):** Mapped all feasible single-LC placements (`[5..16]`, `[6..15]`, `[6..16]`, `[8..18]`, `[9..19]`, `[10..18]`, `[12..22]`, `[14..22]`, `[15..23]`), proving `t = 10..18` `dW[10] = MSB` guided `UNSAT` in `1.64 s` (`dW[18] == dW[11]` contradiction) and `tail = 0` `[14..22]`/`[15..23]`/`[15..24]` `MSB`-guided `UNSAT` in `2.55–4.49 s`.
- **Conflict-capped Depth-5 `SHA-256` run (`wave81b8`, `55 s`, 64 cores, `100%`-disjoint `sm(sm(seed))`):** `694,844` roots (`16,000×` higher root rate than uncapped `wave75j`), confirming `CaDiCaL` at `1,200` conflicts stalls before `D4` (motivating a dedicated `SHA-256` `s0` automaton for `D5`).
