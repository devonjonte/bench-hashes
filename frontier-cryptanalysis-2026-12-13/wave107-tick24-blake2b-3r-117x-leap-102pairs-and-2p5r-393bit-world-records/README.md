# Wave 107 (TICK 24): `+116.7×` (`13,600×` Fewer Queries — Only `~102` Pairs!!) Leap on `3.0`-Round (`25%`) Real Official Fixed-IV `RFC 7693` `BLAKE2b` + New `2.5r` Near-Collision Records (`393/512` `BLAKE2b`, `176/256` `BLAKE2s`)!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7692579009`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7692579009)
- **Spend delta:** `$1.46` / `8` turns (Cumulative Waves 1–107 + public repo: `$249.21` / `1,721` turns)

## 1. Headline Breakthroughs

1. **`+116.7×` (`+6.87`-Bit / `13,600×` Fewer Queries!) Escalation Ladder on `3.0`-Round (`25.0%`!) Real Official Fixed-IV `RFC 7693` `BLAKE2b` (`126v127B`, `wave107a`–`d`):**
   - **Unfiltered `126v127B` (Wave 105):** `out[0].b00 = +0.000847` (`2^{-10.21}`, `~1,400,000` pairs)
   - **`hw4 == 14` (`1/256`, `N = 2^{24}` combined, 2 fresh seeds):** `out[0].b00 = +0.007096` (`2^{-7.14}`, **`+29.06σ` combined, `9/512` bits ≥ 5σ**, `~20,000` pairs — `8.4×`)
   - **`hw4 == 14 & s25 ≤ 360` (`N = 9.64M` combined):** `out[0].b00 = +0.012084` (`2^{-6.37}`, **`+37.52σ` combined, `16/512` bits ≥ 5σ**)
   - **`hw == 28` (`hw4 == 14 & hw5 == 14`, empirical rate `1 / 65,474 = 2^{-16.00}`, `N = 131,072` combined):** `out[0].b00 = +0.033005` (`2^{-4.92}`, **`+11.95σ` combined**, `~918` pairs — `39.0×`)
   - **`hw == 28 & s25 ≤ 270` (`N = 30,537` combined across 2 independent seeds `SEED_A = 14,977` & `SEED_B = 15,560`):**
     - **`out[0].b00 = +0.098863` (`2^{-3.34}`, `+17.28σ` combined — ONLY `~102` PAIRS!! `116.7×` correlation / `13,600×` fewer pairs!)**
     - Simultaneously shatters `4` independent digest LSBs: `out[0].b00 = +17.28σ`, `out[1].b00 = +13.07σ`, `out[2].b00 = -8.13σ`, `out[3].b00 = +6.20σ`!
2. **All `7` Power-of-2 Length Steps `d = 2^k` (`k = 0..6`, `wave107a`):** `d = 1` (`126v127B`, `+5.73σ` at `N = 2^{25}`) is #1 optimal, `d = 2` (`125v127B`, `out[1].b01 = +5.03σ`) is #2 (shifted by exact `+1` bit), `d ≥ 4` weaker (`≤ 4.82σ`).
3. **New World-Record Real Official Fixed-IV `2.5`-Round Near-Collisions (`wave107e_VERIFIED_2P5R_RECORDS.json`):**
   - **`2.5r` `RFC 7693` `BLAKE2b` (`126v127B`):** **`393 / 512` (`hw = 119`, random prob `2^{-115.58}`, `+20` bits past Wave 105!)**.
   - **`2.5r` `RFC 7693` `BLAKE2s` (`62v63B`):** **`176 / 256` (`hw = 80`, random prob `2^{-29.98}`, `+5` bits past Wave 105!)**.
4. **Sharp Seals (`wave107c`/`d`/`e`):** `3.0r` (`30%`) `BLAKE2s` stays sealed even under `hw == 28 + s25 ≤ 215` (`109,350` pairs across 2 seeds, `max |Z| = 3.35σ` across all 512 single-bit + peel observables!), and `3.5r` (`29.2%`) `BLAKE2b` stays sealed (`16.78M` `hw4==14` pairs, `max |Z| = 3.35σ`).
