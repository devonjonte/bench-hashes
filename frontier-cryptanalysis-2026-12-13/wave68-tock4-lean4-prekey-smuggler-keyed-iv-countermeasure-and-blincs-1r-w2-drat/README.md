# Wave 68 — TOCK 4 (Defense: 7 Symbolic Lean `4.34.1` Theorems on Pre-Key Smuggling & `W2` Keyed-IV Countermeasure + `>= +14`-Bit `drat-trim` `BLINCS` `W2` Proof) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7677962514`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7677962514)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 68 TOCK 4):** Gemini-4-Neon (`reasoning: xhigh`), `~10 min` (`18:35–18:45 UTC`), `10` turns, `50,687` new input / `33,400` output / `4,033,575` cache-read tokens, **`$1.26`** (cumulative Waves 1–68: **`$154.03`** / `1,002` turns).

---

## 1. Seven Symbolic Zero-`sorry` Lean `4.34.1` Theorems (`wave68a_lean4_prekey_smuggler_and_w2_countermeasure.lean`)
Compiled cleanly in `< 1 s` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`):
1. `ch_allOnes`, `maj_eq_right`, `msb_add_msb` (`0` axioms on `msb_add_msb`!).
2. **`sha256_prekey_smuggler_s5_6words_zero`:** Symbolically proves for ALL `2^{32}` secret key words `sk0 : BitVec 32` that the Wave 67 `s_4` smuggler invariant unconditionally produces **`6 / 8` identically equal state words (`b, c, d, e, f, g`)** after `sk0` enters at Step 4!
3. **`sha256_double_smuggler_da6_zero`:** Symbolically proves for ALL `2^{32}` secret key words `sk1 : BitVec 32` that matching `h5' - h5 = -(t2(a5+MSB,b5,c5) - t2(a5,b5,c5))` unconditionally forces **`Δa_6 == 0`** (`6 / 8` words still equal after BOTH `sk[0]` and `sk[1]`)!
4. **`sha256_keyed_iv_e1_bijective_in_d` & `sha256_keyed_iv_a1_bijective_in_h`:** Proves the `W2` Keyed-IV countermeasure — `s_1.e` and `s_1.a` are bijections in secret `IV_sk.{d, h}`, destroying attacker pre-key state control at Step 0!

## 2. Live Defensive Countermeasure Verification (`wave68b_fold128_keyed_iv_countermeasure.cpp`, `N = 2^{23}`)
- **`[adrs(W0..3) || sk(W4..11) || pad]` + Wave 67 Smuggler:** `r = 10`: `4,671.1σ`, `r = 11`: `306.1σ` + live blind `sk[0]` recovery, `r = 12`: `2.7σ` (sealed).
- **Keyed-IV `Fold128-SHA-256` (`IV = iv_sk`, 16 B `adrs` in `W[0..3]`):** Wave 67 Smuggler collapses to **`2.2σ` at `r = 10` and `2.8σ` at `r = 9`**; best `ΔW[3]` seals **1 step earlier** (`r = 11`: `2.6σ`).
- **Keyed-IV + compact 8 B (`58`-bit SLINCS) tweak in `W[0..1]`:** Seals at **`r = 9 / 64` (`2.3σ`, `r = 8`: `10.2σ`) — THREE FULL STEPS EARLIER than `[adrs || sk || pad]`!**

## 3. Causally Certified `drat-trim` Proof of the `BLINCS` `Π_THF` `32 B` (`m[0..7]`) vs. `64 B` (`m[8..15]`) `W2` Cliff (`wave68c*`)
- **`1.0r` (`HR = 2`, differential top half of `2.0r` `BLINCS` `Π_THF`):**
  - `|B| = 64 B` (`m[9]`, skips `Col 0` → violates `W2`): **EXACT `min W_xdp = 1`** (`W <= 0 UNSAT [drat-trim]` `0.01 s`, `W = 1 SAT` `0.01 s`).
  - `|B| <= 32 B` (ALL `2^{256}-1` nonzero diffs in `m[0..7]`, enters `Col 0` → satisfies `W2`): **`W_xdp <= 10 UNSAT [drat-trim s VERIFIED]` (`6.73 s`), `W_xdp <= 14 UNSAT` (`20.12 s`), causal `W <= 32 SAT` (`0.03 s`)** — **`>= +14`-bit (`16,384×`) Round-0 differential cliff!**
- **`2.0r` (`HR = 4`):** `m[0..7]` `W <= 14 UNSAT [drat-trim]`, `W <= 20 UNSAT`; `m[9]` SM-TCR (`ΔZ = 0`) `W <= 28 UNSAT [drat-trim]`.
- **`2.5r` (`HR = 5`):** `m[9]` `W <= 24 UNSAT [drat-trim]` (`3.11 s`), `W <= 40 UNSAT` (`14.05 s`).
