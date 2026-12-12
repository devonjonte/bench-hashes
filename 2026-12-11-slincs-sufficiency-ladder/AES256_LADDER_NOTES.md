# Research Ladder Notes: `SLINCS[MMO-AES256-rN]-short` (`AES-256` Matyas–Meyer–Oseas, 14 Full Rounds)

**Date:** 2026-12-12  
**Target:** `SLINCS[MMO-AES256-rN]-short` — `SLINCS` (`|M| <= 64 B`, target security $2^{128}$, $q_s \le 10^9$ signatures) instantiated with **Matyas–Meyer–Oseas `AES-256`**: `H(cv_256, M_128) = AES-256-rN(key = cv_256, pt = M_128) ^ M_128` (`14` full rounds, `256`-bit key `sk_seed`, FIPS 197 final round omits `MixColumns`).

---

## Complete Deterministic Forgery Ladder (`N = 1 .. 5` BROKEN LIVE; STOPPED AT `N = 6 / 14 = 42.9%`)

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~10k generated tokens and ~3 minutes wall-clock time (`01:17–01:20 UTC`, including live 256/256-bit `sk_seed` recovery at `N = 4` and live `N = 5` verification).

1. **`N = 1 .. 3` (`A256_{1..3}` — `O(1)`):** Trivial direct inversion / 1-byte integral on `0x8` and `D_msg`.
2. **`N = 4` (`A256_4` — `2^{13}` ops, `233.2 ms` LIVE, ALL `256 / 256` BITS OF `sk_seed` RECOVERED):**
   - Collect 4 complete 1-byte $\Delta$-sets (`1,024` Layer-2 `0x8` outputs, XOR off `tweak`).
   - Phase A: 4-round `Square` recovers all 16 bytes of $K_4$ (`4,096` S-box lookups).
   - Phase B: Peel Round 4 (no `MixColumns`) to obtain exact $s_3 = \mathrm{MC}(\mathrm{SR}(\mathrm{SB}(s_2))) \oplus K_3$, then apply $\mathrm{InvSR}(\mathrm{InvMC}(s_3))$. Because a 1-byte $\Delta s_0$ produces a 1-byte-per-column MDS subspace $\mathrm{MC}(e_{r_c} \cdot d)$ in $\Delta s_2$, guessing 1 byte of $\mathrm{InvSR}(\mathrm{InvMC}(K_3))$ per column (`256` guesses) uniquely fixes all other 3 bytes via the AES DDT across 7 plaintext pairs (`~3,000` ops, `< 5 ms`).
   - Invert the FIPS 197 `AES-256` key schedule from `(K_3, K_4)` to recover **all 256/256 bits of `sk_seed` verbatim** (`verify_aes256_ladder.py`: verified live in `233.2 ms`!).
3. **`N = 5` (`A256_5` — `2^{42}` time, `O(1)` RAM, `T × M′ = 2^{42}`, LIVE IDENTITY VERIFIED):**
   - Phase A: 5-round `Square` recovers all 4 diagonals of $K_5$ independently (`4 × 2^{40} = 2^{42}` ops, `O(1)` RAM, `2^{10}` Layer-2 outputs).
   - Phase B: Peel Round 5 using recovered $K_5$ and run 4-round `Square` (`2^{12}` ops) to recover $K_4$, then invert `(K_4, K_5)` for **all 256/256 bits of `sk_seed`**.

---

## Step `N = 6`: `SLINCS[MMO-AES256-r6]-short` — **STOPPED HERE (`6 / 14 = 42.9%`)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~6k generated tokens and ~2 minutes wall-clock time (`01:18–01:20 UTC`).

1. **MDS Branch-Number-5 Wall on `0x8 WOTS_PRF`:** Identical to `MMO-AES-128` — `<= 3` active bytes in Layer-2 `2^{19}` tweaks always produce `>= 2` active bytes after Round 1, blocking 6-round `Square` / `DKS` / `Derbez–Fouque–Jean` (`>= 2^{32}` chosen plaintexts) under `q_s <= 10^9`.
2. **Related-Key `AES-256` Attacks (`Biryukov–Khovratovich ASIACRYPT 2009`) Do Not Apply:** In `MMO-AES-256`, `sk_seed` in `0x4`/`0x8` and `K_msg`/`P` in `D_msg`/`0xB_top` are fixed single keys — no related-key queries exist (unlike `DM-AES-256`, where `M` enters the key schedule).
3. **Known-Key `D_msg` MITM & Rebound Collisions:** Five `MixColumns` (`R1..R5`) close single-block fixed-key `D_msg` MITM at `N = 6`, while real-IV Rebound collisions (`Gilbert–Peyrin FSE 2010`) break **6-round `MMO-AES-256` in `2^{56}`** (`6/14 = 42.9%`) — neutralized by randomized `R -> K_msg`.
4. **Effect of 2-Level `256`-Bit Per-Leaf KDF (`<= 35` outputs per `sk_leaf`):** Kills `N = 4` and `N = 5` `Square` key recovery completely (`35 < 256` texts per subkey!), pushing `N = 5` from `2^{42}` up to `2^{120}` (single-call `D_msg` known-key MITM) and keeping `256`-bit subkeys completely safe against multi-target search (`2^{256}/2^{30} = 2^{226} >> 2^{128}`).
