# BLINCS-128 (`rev 2026-12-10-r1`, `ffdc55c`) White-Box Audit of 64-Byte Quad XOF (`0x4`/`0x8`), 206-Bit `H_MSG_FIN`, and `w=5` `WOTS-MT`

- **Host:** `x86-workhorse` (64-thread AMD Threadripper 7975WX), ChaCha20-20 PRNG, built-in canonical `2026-12-10-r1` `0x4`/`0x8` KAT self-test PASS.
- **Headline finding on 64-byte Quad XOF (`0x4 FORS_PRF`, `0x8 WOTS_PRF`, `b=0, m=0`):**
  - Not a 7-round break (`HR >= 4` empirical DL/boomerang vanishes; `HR=4` Wallen linear `full512 >= 9`; CBDP saturates at `HR=2`).
  - Measurable white-box margin loss & new attack surface vs 32-byte folded `BLAKE3` (`y = s[0..7] ^ s[8..15]`):
    1. Exact DRAT Wallen linear at `HR=2` drops from `>= 11` (`lower`) to **`1` (`full512`, empirical fixed-key `cor = +1.00000` over 65,536/65,536 counters!)**.
    2. `N=2^28` boomerang extends by **`+1` half-round** (`HR=2 -> HR=3`, `z = +9.05 sigma` on cross-lane `w = y ^ z = s[0..7] ^ sk_seed`).
    3. `N=2^30` `HR=3` DL amplifies **`48x` (`984.9 sigma` on `z = s[8..15]^h`) to `136x` (`2,796.2 sigma`, `|c_K|=0.142` on `w = s[0..7]^h`)**, turning `dtlo=b31` and `t->t+1` from noise into `526–2,050 sigma` signals.
    4. `HR=2` 32-bit `t_lo` cube balanced bits increase **`27x`** (`1/256 -> 27/256`).
    5. Passively leaks **`247,361` complete 512-bit invertible states** and **`155.9M` cross-lane `(y_r, z_r)` pairs** over `q_s = 10^9` signatures, re-opening Class 3a (`s[8..15]^h`) from `T0` to `T5` and entering the ChaCha-7 PNB backward-inversion model.
  - Switching `0x4`/`0x8` to 32-byte Dual PRF costs `0` Verify (`0.00%`), `0` R1CS (`0.00%`), `0 B` sig/PK, and only `+7.3%` Sign / `+5.4%` KeyGen compressions (`~+3–4%` real wall clock on `m=0` SIMD).
- **Other `2026-12-10-r1` checks:** `0x2 H_MSG_FIN` (206-bit exact parsed digest) confirmed `+1` HR separation vs 2-call `H_MSG`; `0x9 WOTS_CHAIN` (`w=5`, 1-step & 4-step) confirmed `0/64` fixed-key `SM-UD` >5σ at `HR=2..14`; RX mismatch across all 12 domains `0x1`–`0xC` is `62–68` bits before key bits.
