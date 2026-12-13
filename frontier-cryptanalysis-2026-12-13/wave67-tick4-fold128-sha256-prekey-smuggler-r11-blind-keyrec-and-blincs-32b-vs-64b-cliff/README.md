# Wave 67 — TICK 4 (Pure Offense: SLINCS-Sufficiency on `Fold128-SHA-256` `Π_PRF` & `BLINCS` `2.0r` `Π_THF`) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7677658935`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7677658935)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 67 TICK 4):** Gemini-4-Neon (`reasoning: xhigh`), `~20 min` (`18:14–18:35 UTC`), `13` turns, `125,445` new input / `103,096` output / `4,011,993` cache-read tokens, **`$2.52`** (cumulative Waves 1–67: **`$152.77`** / `992` turns).

---

## 1. Closed-Form `O(1)` Pre-Key Smuggler & Live Blind Secret-Key-Bit Recovery on `11`-Step `W1+W2`-Hardened `Fold128-SHA-256` `Π_PRF` (`wave67a`–`wave67i`)
- **Vulnerability in `[adrs(W0..3) || sk(W4..11) || pad]`:** Because `adrs` runs steps `t = 0..3` *before* `sk` enters at `t = 4`, the attacker controls `s_4` completely with `prob = 1.000`.
- **Single-Step Pre-Key Smuggler (`wave67c`):** Choosing `a_3 = a_2` (`a_2.b31 == IV[0].b31 = 0`), `Δa_1 = 0x80000000`, and `e_4 = 0xffffffff` kills `5/8` words of `Δs_4` AND forces **`6/8` words of `Δs_5` (`b, c, d, e, f, g`) IDENTICALLY ZERO FOR ALL `2^{256}` SECRET KEYS `sk`** (verified causally: `Δs_5 = (80000000, 0, 0, 0, 0, 0, 0, Δh_5)`).
  - **`r = 10 / 64`:** Jumped `243×` from unfiltered `13.6σ` (`+0.0033`) to **`4,671.1σ` (`+0.8064`, `~2` pairs, `31/128` bits `>= 6σ`)**!
  - **`r = 11 / 64`:** Live break at **`306.1σ` (`+0.05285`, `~360` pairs, `5/128` bits `>= 6σ`)**, confirmed across **`8/8` independent unknown `256`-bit keys** (`151.8σ–154.7σ`/key, `433.7σ` combined)!
- **Key-Gated `100.0%` `Δa_6 == 0` Double-Smuggler & Blind Secret-Key-Bit Recovery (`wave67h`, `wave67i`, 100%-distinct zero-duplicate pairs, `r = 20` negative control `2.5σ`):**
  - Adding `a_4.b31 == 1` and `a_4.{29,18,9} == a_3.{29,18,9} == 0` produces **`100 / 100 (100.0%)` `Δa_6 == 0` on the unique true 3-bit secret class `Σ_0(sk[0]+C_0).{29,18,9}` vs. `0 / 100 (0.0%)` on all 7 wrong classes**!
  - Comparing `O[3].b01` across `even` vs. `odd` classes (`+0.070` vs `+0.038`) blindly recovered the exact secret key bit **`Σ_0(sk[0]+C_0).b09`** on **`8 / 8 (100%)` independent keys** at `N ≈ 63k` (`wave67h`) and **`13 / 16` independent keys** (`13 / 13 = 100%` whenever `gap >= 1.8σ`) at `N ≈ 30k` (`wave67i`)!
  - **Sharp `r = 12 / 64` seal:** Even under `1,946,049` 100%-distinct `Δa_6 == 0` pairs, `r = 12 / 64` remains sealed at **`2.7σ`** (matching `r = 20` control `2.5σ`).

## 2. Exact `32 B` (`T_2`) vs. `64 B` (`|B| > 32 B`) `W2` Cliff on `2.0r` `BLINCS` `Π_THF` (`wave67a`, `N = 2^{23}` per word across all 16 words!)
- **`2.0r` (`HR = 4`, `N = 2/7`) `BLINCS` `Π_THF`:**
  - `|B| <= 32 B` (`m[0..3]` = `16 B` `T_1`, `m[4..7]` = `32 B` `T_2`): **ALL `8/8` words completely SEALED (`<= 3.6σ`)** on both 1-bit outputs and 2-bit quarter-`G` peels (every word enters Column Round 0 -> `W2` holds!).
  - `|B| = 64 B` (`m[9, 11, 13, 15]`): **LIVE `417.2σ–433.2σ` (`+0.144`–`+0.150`, ONLY `~45` PAIRS!!)** on `Z[a].b15 ^ Z[b].b08` (`41.5σ–43.1σ` on 1-bit outputs) — because `m[8..15]` skip Column Round 0 (`W2` violated for `|B| > 32 B`!).
- **`2.5r` (`HR = 5`) `BLINCS` `Π_THF`:** **ALL `16/16` words (`64 B`!) completely SEALED (`<= 4.2σ` across `134M` pairs)**!
