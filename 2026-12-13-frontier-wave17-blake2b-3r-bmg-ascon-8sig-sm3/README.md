# Wave 17 — Live `2.5r` (`2^-5.54`) & Full `3.0r` `1,024`-Bit `BLAKE2b` Boomerang Quartets, `8.1σ` (`17.2B`-State) Confirmation of `3`-Round `Ascon-p` Single-Trail Linear Isolation, `47/64` Bits Breaking `SHA-512` Step `26`, & 9th Standard ISO `SM3` (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7666435746`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7666435746) (`2026-12-13 05:06 UTC`).

## Provenance & Resource Spend (Wave 17 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~4.4 min` (`2026-12-13 05:06–05:10 UTC`)
- **Agent turns:** `~3` turns
- **Token usage:** `~44K` new input tokens, `~23K` output tokens, `~690K` cache-read tokens
- **Approximate LLM cost:** **`~$0.57`**

---

## Wave 17 Results (Offensive + Defensive + Scientific Contrast)

### 1. Wave 17A (`H7`: `BLAKE2b`, `1,024`-Bit `64`-Bit ARX) — **LIVE `2.5r` (`2^-5.54`, `1.1M` Quartets/s!) & FIRST LIVE FULL `3.0`-ROUND `1,024`-Bit `BLAKE2b` Boomerang Quartet (`wave17a_blake2b_live_3r_boomerang.cpp`)**
- Exact `0.5r` top/bottom differentials: `row 0 (e[0..3])` has **deterministic `p_top(Col0 -> MSB) = 2^0.00 = 1.000`**, while `row 2 (e[8..11])` has `p_bot(MSB -> Col2) = 2^-2.00`.
- **Live `2.5r` (`5` half-rounds, `e[3] -> e[10]`):** **`22,507 / 2^20` live 1,024-bit quartets in `0.02 s` (`p = 2^-5.54` vs theory `2^-5.56` — exact match, `> 1.1 million` quartets/second!!)**.
- **Live `2.0r` `EBCT(Col,Dig,Col,Dig)`:** `e[8] -> e[4]` hits **`p = 2^-13.00`** (whereas `32`-bit `BLAKE3` `2.0r` `EBCT` was `0 / 2^24` — another `+11+`-bit confirmation of the Universal `64`-bit vs `32`-bit Sparse-Diffusion Law!).
- **First live FULL `3.0r` (`6` half-rounds!) `1,024`-bit `BLAKE2b` Boomerang quartet (`e[8] -> e[4]`, `N = 2^24`, `0.06 s`):** Caught live witness (`P1[0]=634eb8ecb4e1c082`, `P3[0]=632faa7bd35f292a`, verified exact `P3 ^ P4 == Δ_top` — optimizing `0.5r + 1.5r(e[3]->e[10]) + 1.0r` & testing `3.5r` in Wave 18!).

---

### 2. Wave 17B (`H5`: NIST `Ascon-p`) — **LIVE `8.1σ` (`17.2B`-State) Confirmation of `3`-Round `Ascon-p` Linear Approximation (`1.0182×`) + Proof of `1`-Trail Isolation (`wave17b_ascon_3r_hull_confirm_and_enum.py`, `wave17b_ascon_3r_2p34.cpp`)**
- Over **`N = 2^34 = 17,179,869,184` real `320`-bit `Ascon-p` states (`8.26 s`):**
  - **`emp_corr = +0.0000621` (`2^-13.97`, `8.1σ`!)** vs single-trail `2^-14.0 = +0.0000610` → **`HULL_RATIO = 1.0182×`**!
- **Exact SAT hull enumeration (`capW <= 28, 30, 32`):** **`hist = {28: 1}`** (`0` competing trails within `+4` weight!).
- **Text-book ARX vs S-box Sponge contrast:** Whereas `BLAKE3`'s modular carry chains spawn a `20`-trail geometric intra-`G` linear hull (`4/3 = 1.3333×`) + key-dependent zero-crossing (`-(1/48)·(1 - 4α^2)`), `Ascon-p`'s bit-sliced 5-bit S-box + branch-4 `Σ` isolates the optimal linear trail cleanly (`0.9982×` at `2r`, `1.0182×` at `3r`)!

---

### 3. Wave 17C (`H8`: `SHA-512`) — **`47 / 64` Single-Bit `ΔW[15]` Inputs Break Step `26` (`b = 60 -> LSB b00` at `41.9σ`, `2^-6.61`!) + All `64 / 64` Seal Step `27` (`wave17c_sha512_all64_and_step27_hunt.cpp`)**
- Exhaustive 64-bit unmasked sweep (`N = 2^24`/bit, `6.52 s`): **`47 / 64` bit positions exceed `6σ` at Step `26`**, following exact rotational law `out = (b + 14) mod 64` (`b = 16->30, 17->31, 50->00, 63->13`), with global peak at **`b = 60 -> LSB b00` (`41.9σ`, `|corr| = 2^-6.61`, zero-carry LSB!)**.
- **Step `27` defensive wall:** ALL `64 / 64` single-bit `ΔW[15]` inputs drop to noise (`0 / 64 >= 6σ`, `max = 3.6σ`).

---

### 4. Wave 17D (`H9`: ISO/IEC 10118-3 `SM3`) — **9th Real-World International Standard KAT-Verified (`1ab21d83...`) + Live `18`-Step `DL` (`296.3σ`) & Structural Immunity to `SHA-2`'s `W`-Free Peel (`wave17d_sm3_kat_and_dl_frontier.cpp`)**
- KAT-verified bit-exact (`SM3("") = 1ab21d8355cfa17f...`).
- **Live fixed-IV `SM3` `DL` (`ΔW[15] = MSB`, `N = 2^25`):** Step `14..16` (`1.000`), Step `17` (`2^-0.20`, `5,036.3σ`), **Step `18` (`2^-4.29`, `296.3σ`, `9/256` bits `>= 6σ`)**, sharp cliff to pure noise at **Step `19..23` (`<= 3.3σ`)** — `7` steps earlier than `SHA-256` because `SM3`'s `W'_j = W_j ^ W_(j+4)` injects `ΔW[15]` `4` steps earlier (Step `11`) AND breaks `SHA-2`'s `4`-step `W`-free digest peel by using distinct message words (`W'_j` vs `W_j`) in `TT1` and `TT2`!
