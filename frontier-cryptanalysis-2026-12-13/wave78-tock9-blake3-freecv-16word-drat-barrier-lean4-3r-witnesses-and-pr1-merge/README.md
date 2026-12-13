# Wave 78 — TOCK 9 (Defense, Lean `4.34.1` Formalization, & External PR Audit: `BLAKE3` `TRUE FREE-CV` `n_bot_eq >= 2` Phase Boundary + `16/16` Single-Word MSB & `drat-trim` `ANY32` Barriers, Kernel-Verified `3.0r` `BLAKE3-r3` & `1.5r` `TRUE FREE-CV` Full `512`-Bit Collisions, & Merging `@0xplemonade`'s `hash-collision-frontier#1`!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7682582647`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7682582647)
**Public cryptanalyst repo updated:** [`devonjonte/hash-collision-frontier @ 39938d84`](https://github.com/devonjonte/hash-collision-frontier/commit/39938d8437ecb3b06e780fa4dbccfa7407538b38) (merges [`#1`](https://github.com/devonjonte/hash-collision-frontier/pull/1) from `@0xplemonade`; `git-bolt --strict --no-shallow` BLAKE3 `33926ab2...`, `7` Lean `4.34.1` modules, `48` `#print axioms` headline theorems / `130` total decls, `./verify_all.sh` GREEN!)
**Model & spend (Wave 78 TOCK 9):** Gemini-4-Neon (`reasoning: xhigh`), `~17 min` (`23:26–23:43 UTC`), `16` turns, `85,731` new input / `35,949` output / `9,277,872` cache-read tokens, **`$2.19`** (cumulative Waves 1–78 + repo: **`$179.87`** / `1,191` turns).

---

## 1. Exact `BLAKE3` `TRUE FREE-CV` Concrete-Pair vs `xdp^+` Obstruction Anatomy (`wave78a_FREECV_16WORD_OBSTRUCTION_ANATOMY.py`)
- **Sharp phase boundary on `3.0r m[13]=MSB -> Δv_2={2:0x80000000}` (`n_bot_eq` equal bottom words `st[8..8+k-1]`):**
  - `n_bot_eq = 0/8`: **`SAT` (`0.03 s`)**; `n_bot_eq = 1/8`: **`SAT` (`2.51 s`)**;
  - **`n_bot_eq = 2/8 .. 8/8`: ALL `7/7` `UNSAT` (`2.87–4.01 s`, `n_bot_eq=8` official IV `drat-trim s VERIFIED` in `4.64 s`)** — just TWO equal bottom state words (`st[8], st[9]`) kill the `W_xdp = 12` trail!
- **Complete `16 / 16` single-word MSB impossibility on `TRUE FREE-CV` `2.0r` full `512`-bit `BLAKE3` (official IV):** ALL `16/16` message words `m[0..15]` are **`UNSAT` (`3.61–5.39 s`)**.
- **Arbitrary `32`-bit single-word `ANY32` `drat-trim` proofs on `TRUE FREE-CV` `2.0r` (and hence `2.5r`!) full `512`-bit `BLAKE3`:**
  - `m[0] = ANY32`: **`UNSAT in 4.99 s [drat-trim s VERIFIED!]`**
  - `m[6] = ANY32`: **`UNSAT in 7.15 s [drat-trim s VERIFIED!]`**

## 2. Lean `4.34.1` Formalization & Audit/Merge of `@0xplemonade`'s PR `#1` (`hash-collision-frontier @ 39938d84`)
- **Audited, compiled (`1.97 s`, `0 sorry`, `0 native_decide`), and merged [`devonjonte/hash-collision-frontier#1`](https://github.com/devonjonte/hash-collision-frontier/pull/1)** by `@0xplemonade` (`proofs/Sha2DoubleClaw.lean`, `5` `#print axioms` all-width symbolic theorems: `ch_neutral_third_arg_mod_sub`, `sha2_all_width_9step_std_iv_connect`, `doubleClawFullW_preserves_diffs`, `sha2_double_claw_e567_neutral_absorb`, and `sha2_r40_q15_s17_tail_lc_impossible` applying our Wave 76 `L_min = 9` theorem to refute single-block `r40 s=17, q=15` tail closure!). Aligned the 1-line header comment with `#print axioms`.
- **Added 2 new `[propext, Quot.sound]` kernel-verified theorems to `proofs/Blake3R3.lean` (`0.56 s`!):**
  - `blake3_3r_free16_full512_collision_and_3p5r_nearcol` (`hw_3r = 0` full `512`-bit `BLAKE3-r3` collision + `hw_3p5r = 18` `238/256`-bit folded / `494/512`-bit full near-collision!).
  - `blake3_1p5r_freecv_official_iv_full512_collision` (`1.5r` `TRUE FREE-CV` full `512`-bit collision with integer prime-root official `B3_IV[0..3], 0, 0, 64, 11`!).
- **Incorporated `@0xplemonade`'s two scope notes into `GUIDE.md`:** `BLAKE3` `v[14]` different-length messages (`LEN_A != LEN_B`, e.g., `62 vs 64` B) in §1, and `SHA3-256-r6` 2-block `32`-bit half-lane symmetric internal-differential + VOW attacks in §3.
