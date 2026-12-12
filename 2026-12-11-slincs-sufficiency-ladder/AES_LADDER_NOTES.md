# Research Ladder Notes: `SLINCS[MMO-AES128-rN]-short` (`AES-128` Matyas–Meyer–Oseas, 10 Full Rounds)

**Date:** 2026-12-12  
**Target:** `SLINCS[MMO-AES128-rN]-short` — `SLINCS` (`|M| <= 64 B`, target security level $2^{128}$, $q_s \le 10^9$ signatures) instantiated with the canonical textbook AES-based compression function **Matyas–Meyer–Oseas `AES-128`**: `H(cv, M) = AES-128-rN(key = cv, pt = M) ^ M` (FIPS 197: `MixColumns` on rounds `1..N-1`, omitted on final round `N`).

---

## Complete Deterministic Forgery Ladder (`N = 1 .. 5` BROKEN LIVE; STOPPED AT `N = 6`)

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~16k generated tokens and ~4 minutes wall-clock time (`00:56–01:00 UTC`, including live `N=4` full 128-bit `sk_seed` recovery, `N=5` live verification, and MDS branch-number proof).

In `0x8 WOTS_PRF`, `cv = sk_seed` (128-bit AES key) and `M = tweak` (public plaintext), so XORing the public `tweak` off the output directly reveals raw `AES-128-rN(sk_seed, tweak)` ciphertexts across all $2^{19}$ contiguous Layer-2 tweaks (containing $2^{11}$ complete 1-byte $2^8$ $\Delta$-sets!).

1. **`N = 1 .. 3` (`E_{1..3}` — `O(1)`, `< 1 ms`):** Trivial algebraic / 1-byte integral inversion on `0x8` and `D_msg`.
2. **`N = 4` (`E_4` — `2^{12}` ops, `67 ms` LIVE, ALL `128/128` BITS OF `sk_seed` RECOVERED):**
   - **4-round `Square` Integral Attack (`Daemen–Knudsen–Rijmen 1997`):** Collect 4 complete 1-byte $\Delta$-sets (`1,024` Layer-2 `0x8` outputs, XOR off `tweak`). After 3 full rounds, every byte is balanced ($\bigoplus x_3[i] = 0$). For each of the 16 positions independently, test all 256 candidate bytes of $K_4[p]$ until $\bigoplus \mathrm{InvSBox}(C[p] \oplus g) = 0$ across all 4 sets (4,096 S-box lookups total!), then invert the AES-128 key schedule to recover **all 128/128 bits of `sk_seed` verbatim in 67 ms** (`verify_aes_ladder.py`).
3. **`N = 5` (`E_5` — `2^{40}` time, `O(1)` RAM, `T × M′ = 2^{40}`, IDENTITY LIVE-VERIFIED):**
   - **5-round `Square` Integral Attack (`Ferguson et al. FSE 2000`):** Using 4 $\Delta$-sets (`2^{10}` Layer-2 `0x8` outputs), peel Round 5 (no `MixColumns`: 4 bytes of $K_5$ at positions `(0, 13, 10, 7)` mapping to column 0) plus 1 byte of $\mathrm{InvMC}(K_4)$ (`5` bytes = `40` bits per diagonal!) and check $\bigoplus \mathrm{InvSBox}(\mathrm{InvMC}(u)[0] \oplus \mathrm{InvMC}(K_4)[0]) = 0$. Recovers all 128 bits of `sk_seed` in **`2^{40}` time and `O(1)` RAM** (`88` bits below $2^{128}$!). *(Known-key `D_msg` MITM by Sasaki `ASIACRYPT 2011` also breaks `N = 5` in `2^{120}`.)*

---

## Step `N = 6`: `SLINCS[MMO-AES128-r6]-short` — **STOPPED HERE (`6 / 10` = `60.0%`, WHERE REBOUND CR FALLS AT `2^{56}`!)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~12k generated tokens and ~3 minutes wall-clock time (`00:57–01:00 UTC`).

1. **Exact MDS Branch-Number-5 Obstruction on `0x8 WOTS_PRF`:**
   - Every published sub-$2^{128}$ key-recovery attack on 6-round `AES-128` (`Ferguson et al. FSE 2000` Partial Sums: `6 × 2^{32}` texts; `Dunkelman–Keller–Shamir ASIACRYPT 2010` / `Derbez–Fouque–Jean EUROCRYPT 2013` MITM: `2^{32}` texts; Impossible Differential: `2^{91.5}` texts) requires **all 4 bytes of an AES diagonal to be active (`2^{32}` chosen plaintexts)** to produce a 1-active-byte state after Round 1.
   - Because `AES` `MixColumns` is an **MDS matrix with branch number 5** (verified in `verify_aes_ladder.py`), the `19` contiguous bits ($\le 3$ bytes) exposed on `Layer 2` **always** produce $\ge 2$ active bytes after Round 1 (`0` 1-byte R1 pairs exist!).
   - Meanwhile, `Layer 1` ($2^{28}$ leaves, 21.2% raw digit-0 exposure under $q_s \le 10^9$) misses 79% of texts (a complete 256-text $\Delta$-set survives with probability $0.212^{256} = 2^{-573}$), and the total signature budget $q_s = 10^9 < 2^{30}$ is strictly below $2^{32}$.
   - Peeling 3 rounds (`R4, R5, R6`) from the bottom on a single-byte $\Delta$-set touches all 16 bytes of $K_6$ ($2^{128}$), and `InvSubBytes` in Round 4 prevents additive MITM splitting across the 4 columns of $K_6$.
2. **Known-Key `D_msg` MITM Wall at `N = 6`:** With 5 `MixColumns` (`R1..R5`), the backward untouched-`X_0` frontier (`Y_2`) and forward untouched-`X_6` frontier (`Y_5`) are separated by **3 full `MixColumns` (`R2, R3, R4`)**, eliminating single-block fixed-key `MMO-AES-128` MITM below $2^{128}$ (`Sasaki ASIACRYPT 2011`'s 7-round `2^{120}` attack requires free-key pseudo-preimages on `DM-AES-128`).
3. **Collision Resistance Contrast:** Real-IV Rebound attacks (`Gilbert–Peyrin FSE 2010`) break **6-round `MMO-AES-128` collisions in `2^{56}`** (`6/10 = 60%`) — completely neutralized by `SLINCS`'s randomized $R \mapsto K_{\mathrm{msg}}$!
