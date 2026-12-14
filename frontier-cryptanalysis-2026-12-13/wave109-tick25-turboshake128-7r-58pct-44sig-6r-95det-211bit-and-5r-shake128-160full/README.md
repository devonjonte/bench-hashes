# Wave 109 (`TICK 25` — Quarter-Century Offense Milestone): Live `7 / 12`-Round (`58.3%`, `+44.3σ`, `~266` Pairs) Break & `6 / 12`-Round (`50.0%`) `95/256`-Bit Deterministic Break + `211/256` Near-Collision on Official `RFC 9861` `TurboSHAKE128` & `FIPS 202` `SHAKE128`

**Date:** `2026-12-14` · **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7693119889`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7693119889) · **Host:** `x86-workhorse` (`64`-core Zen-4)

## Question & Strategy
Can we push our `2`-bit column-parity-kernel (`ker(θ)` — pairs of input bits in the same `5`-row column whose column-XOR sum cancels to zero, so Keccak's `θ` linear mixing layer leaves them untouched) pure-`GF(2)` `2^{222}` affine subspace (`ΔA_3 = {(4,0,0), (4,2,0)}`) past `5` rounds into **`6 / 12` (`50.0%`, half of full)**, **`7 / 12` (`58.3%`, strictly over half of full)**, and **`8 / 12` (`66.7%`)** rounds of official **`RFC 9861` `TurboSHAKE128`** (`RC[12..23]`, domain separator `D = 0x1F`, `167`-byte single-block padding byte `0x9F`) and **`FIPS 202` `SHAKE128`** (`RC[0..23]`), while also mapping exact `5`-round truncation collision floors across `256 / 224 / 192 / 160 / 128`-bit outputs?

## Key Discovery: Zero-Expansion Round-4 Lock (`hw(ΔA_4) == 2`)
Inside our `2^{222}` pure-`GF(2)` subspace (`R_0 + R_1` locked with probability `1`), `1` in `32` pairs hits exact `2`-bit `ΔA_3 = {(4,0,0), (4,2,0)}` (`2^{217}` valid `167`-byte messages). Because `ΔA_3` lies in `ker(θ)`, `θ_3` does nothing and `ρ_3 ∘ π_3` moves those `2` bits to lane `(0, 3)` bit `27` (index `15`) and lane `(2, 4)` bit `39` (index `22`). Through the nonlinear `5`-bit row S-box `χ_3`, each isolated bit avoids branching with probability `1/4`, so **`1` in `16` exact-`ΔA_3` pairs (`2^{213}` valid `167`-byte message pairs!) keeps the entire `1,600`-bit internal state difference at Hamming weight `2` (`hw(ΔA_4) == 2`) after FOUR full rounds (`4 / 12 = 33.3%` of `TurboSHAKE128`)**.

## Independently Verified Results (`KATs PASS`: `SHAKE128("")` `24r` == Python `hashlib.shake_128`, `TurboSHAKE128("")` `12r` == `1e415f1c...af2c1b74c`)

| Target (`167`-byte real messages, `pad = 0x9F`) | `5` rounds (`41.7%` Turbo) | `6` rounds (`50.0%` — **Half of full** Turbo) | `7` rounds (`58.3%` — **Over half of full** Turbo) | `8` rounds (`66.7%`) |
|---|---|---|---|---|
| **Official `RFC 9861` `TurboSHAKE128` (`RC[12..19]`)** | Live **`253 / 256`** (`hw = 3`, `2^{-234.58}`) | **`95 / 256` DETERMINISTIC** (`corr = +1.000000`, `1`-pair `2^{-95}` FP) + `168/256` bits `≥ 5σ` + live **`211 / 256`** (`hw = 45`, `2^{-87.88}`) near-collision | **LIVE `+44.31σ` combined** (`+31.20σ` + `+31.47σ`, `N = 522,512`, `4.08 s`): **`out[2].b13 = +0.06131`** (`≈ +1/16`, **`~266` pairs!**), `out[1].b09 = -0.0161` (`11.7σ`), `out[3].b59 = -0.0151` (`10.9σ`) | Sealed (`max |z| = 3.70σ`, `0/256`) |
| **Official `FIPS 202` `SHAKE128` (`RC[0..7]`)** | Live **FULL `160 / 160`-bit (`162`-bit zero prefix!) collision** + **`254 / 256`** (`hw = 2`, `2^{-240.99}`) | **`95 / 256` DETERMINISTIC** (`corr = +1.000000`, `1`-pair `2^{-95}` FP) + `168/256` bits `≥ 5σ` + live **`211 / 256`** (`hw = 45`, `2^{-87.88}`) near-collision | **LIVE `+44.23σ` combined** (`+32.20σ` + `+30.35σ`, `N = 523,078`, `3.92 s`): **exact same `3` bits & signs** — `out[2].b13 = +0.06116` (`≈ +1/16`, **`~267` pairs!**), `out[1].b09 = -0.0154` (`11.1σ`), `out[3].b59 = -0.0147` (`10.6σ`) | Sealed (`max |z| = 3.11σ`, `0/256`) |
| **`CONTROL_1BIT_DM` (`N = 2,097,152`)** | `hw = 88`, `0/256` | `max |z| = 2.82σ / 3.59σ`, `0/256`, `0` det | `max |z| = 3.40σ / 2.67σ`, `0/256` | `max |z| = 3.10σ / 3.60σ`, `0/256` |

## Additional Findings
1. **Round-Constant Invariance:** All `95` deterministic `6`-round bits AND all `3` surviving `7`-round biased bits (`out[2].b13 ≈ +1/16`, `out[1].b09 ≈ -1/64`, `out[3].b59 ≈ -1/64`) match across both `RC[12..18]` (`RFC 9861 TurboSHAKE128`) and `RC[0..6]` (`FIPS 202 SHAKE128`), because `ΔA_4 = {(0,3,27), (2,4,39)}` propagates cleanly regardless of the round constant added to lane `(0, 0)`.
2. **Exact `51,200`-Branch `2`-Bit `ker(θ)` `5`-Round Truncation Census (`wave109a`):** `256`-bit `min_hw = 2`; `224`-bit (`SHA3-224`) `min_hw = 1` (`63` branches, `dz ∈ [18..49]`); `192`-bit `min_hw = 1` (`0 / 51,200` hit `hw = 0`); `160`-bit `min_hw = 0` (`155` branches); `128`-bit `min_hw = 0` (`9` branches).
3. **Important Precision Audit on Wave 99 Witness (`w99M1, w99M2`):** Independent KAT verification confirmed Wave 99's `254 / 256` (`hw = 2`) witness uses `RC[0..4]` (`pad = 0x9F`) — making it a live `5`-round **official `FIPS 202` `SHAKE128`** **FULL `160 / 160`-bit (`162`-bit zero prefix!) collision + `254 / 256` near-collision**. Wave 109 now ALSO delivers exact `RC[12..18]` `RFC 9861` `TurboSHAKE128` witnesses at `5r` (`253/256`), `6r` (`211/256` + `95/256` deterministic), and `7r` (`+44.31σ`). Both will be formalized side by side in Wave 110 (`TOCK 25`).

## Files
- `wave109a_5R_SHA3_224_AND_SHAKE128_TRUNCATION_ESCAPE_SCAN.py` — exhaustive `51,200`-branch `5r` truncation floor scan.
- `wave109k_SMASH_RFC9861_RC12_254BIT_160FULL_AND_6R_50PCT_DISTINGUISHER.py` — initial `RC[12..17]` `5r` `253/256` + `6r` `98.56σ` break.
- `wave109n_VERIFY_ALL_WAVE109_5R_6R_7R_RECORDS.py` — KAT-verified `5r/6r/7r/8r` `hw(ΔA_4) == 2` differential sweep & independent witness verifier for both `RFC 9861` `TurboSHAKE128` and `FIPS 202` `SHAKE128`.
- `wave109n_FINAL_VERIFIED_5R_6R_7R_KECCAK_RECORDS.json` — verified witnesses, digests, and full logs.
- `SHA256SUMS`, `BLAKE3SUMS` — dual integrity manifests.
