# Revised Evaluation & Primitive-Instantiation Requirements (`SLINCS-2026-12-10-r2` vs. 2-Level Per-Leaf KDF)

**Date:** 2026-12-12 (Revised after Pass-2 Red-Team & Ascon/ChaCha Consistency Audits)  
**Decision (Agreed with Zooko):** **Keep `SLINCS-2026-12-10-r2` unchanged — drop the 2-level per-leaf KDF proposal.** Instead, codify two rules already present in `SLINCS-2026-12-10-r2` as explicit **Primitive-Instantiation Requirements** for any modern or future primitive `π`.

---

## Why 2-Level Per-Leaf Subkeying Was Rejected

Once all ten families are evaluated consistently against `SLINCS-2026-12-10-r2`'s actual rules (`256`-bit `sk_seed` + `32`-byte folded output), **all ten families satisfy `SLINCS-sufficiency <= Collision Resistance` with zero inversions**, and adding a 2-level `256`-bit per-leaf KDF (`sk_leaf = PRF(sk_seed, adrs_leaf)`, capping exposure at `<= 35` outputs per subkey) leaves the stopping round completely unchanged on **five of six modern primitives**:

| Modern Primitive | CR Frontier | `SLINCS-2026-12-10-r2` (Normative) | With 2-Level `256`-Bit KDF | Frontier Round Delta |
| --- | ---: | ---: | ---: | --- |
| **`ChaCha`** (`20` r, 32 B folded) | `6/20` (`30.0%`) | `2/20` (`10.0%`), stop `N=3` | `2/20` (`10.0%`), stop `N=3` | **0 rounds** (32 B fold already stops at `N=3`) |
| **`BLAKE3`** (`7` r, 32 B folded) | `2/7` (`28.6%`) | `1/7` (`14.3%`), stop `N=2` | `1/7` (`14.3%`), stop `N=2` | **0 rounds** (32 B fold already stops at `N=2`) |
| **`Ascon-Hash256`** (`12` r, 256 b `sk_seed`) | `4/12` (`33.3%`) | `2/12` (`16.7%`), stop `N=3` | `2/12` (`16.7%`), stop `N=3` | **0 rounds** (256 b `sk_seed` already stops at `N=3`) |
| **`SHA-256`** (`64` s) | `39/64` (`60.9%`) | `23/64` (`35.9%`), stop `N=24` | `23/64` (`35.9%`), stop `N=24` | **0 rounds** (`D_msg` dominates) |
| **`MMO-AES-256`** (`14` r) | `6/14` (`42.9%`) | `6/14` (`42.9%`, `2^{120}`), stop `N=7` | `6/14` (`42.9%`, `2^{120}`), stop `N=7` | **0 rounds** (Pass-2 `A256_6` hits single-call `D_msg`; KDF only raises interior `N=4, 5` costs) |
| **`SHA-3`** (`24` r) | `6/24` (`25.0%`) | `4/24` (`16.7%`), stop `N=5` | `2/24` (`8.3%`), stop `N=3` | **`-2` rounds** (`4/24 -> 2/24`; only modern family changed, already at `6×` margin) |

Under the Simplicity Principle, introducing a second key-derivation layer, extra spec text, extra formal-proof obligations, and extra signer logic solely to tighten `SHA-3` from an already-comfortable `4/24` (`16.7%`) to `2/24` (`8.3%`) does not earn its complexity cost.

---

## Explicit Primitive-Instantiation Requirements for Any `SLINCS[π]`

Our ten-family white-box study empirically proves that **five primitive-agnostic instantiation requirements** (all already satisfied by `BLINCS` / `SLINCS-2026-12-10-r2`) govern whether a modern or future primitive `π` preserves `SLINCS-sufficiency <= Collision Resistance`:

1. **Mandatory `>= 256`-bit secret seed (`sk_seed`) — even at the 128-bit security level:**
   - **Requirement:** Secret PRF domains (`0x4 FORS_PRF`, `0x8 WOTS_PRF`) MUST be keyed with at least `256` bits of secret entropy (`sk_seed`), never truncated to `128` bits.
   - **Empirical basis:** On bit-sliced low-degree sponges (`Ascon`), shortening `sk_seed` to `128` bits (`Ascon-128 PRF`, `x_3=0`) allows live `128/128`-bit key recovery in `< 5 s` at `N = 3, 4` and a `2^{109}` sparse-superpoly break at `N = 5/12` (`41.7%`), exceeding `Ascon-Hash256`'s `4/12` (`33.3%`) CR frontier. Keeping `256`-bit `sk_seed` (`Ascon-Hash256`, `320`-bit post-key state) leaves `>= 2^{263}` unrecovered entropy (`2/12`, stop `N = 3`, strictly below CR).
2. **Mandatory non-invertible output folding or capacity truncation on secret PRF domains (`0x4`/`0x8`):**
   - **Requirement:** Secret PRF evaluations MUST hide at least half of the internal permutation state before output (e.g., `32`-byte folding `y[i] = Z[i] ^ Z[i+8]` on 512-bit ARX blocks, or reading strictly from the rate while keeping `>= 256` bits of sponge capacity hidden). Implementations MUST NOT expose the full invertible state or raw additive feedforward `Z = x_N + x_0`.
   - **Empirical basis:** Exposing raw 64-byte unfolded feedforward (`r1` draft style) enables backward PNB peeling and creates CR inversions on both `BLAKE3` (`2.5/7 = 35.7% > 2/7 = 28.6%` CR, `~2^{41}`) and `ChaCha` (`6/20` at `2^{77.4} < ~2^{104}` CR). Enforcing 32-byte folding collapses both immediately (`BLAKE3` `1/7 = 14.3%`, `ChaCha` `2/20 = 10.0%`).
3. **Fixed-key block-cipher hashing mode (MMO/MP, never attacker-controlled key schedule):**
   - **Requirement:** When instantiating `SLINCS[π]` from a block cipher `E_K(X)`, message/tweak inputs MUST enter the data path under a fixed key (`cv = K_msg`, `P`, or `sk_seed` in Matyas–Meyer–Oseas / Miyaguchi–Preneel mode), NOT the key schedule (Davies–Meyer).
   - **Empirical basis:** Fixed-key `MMO-AES-256` completely eliminates Biryukov–Khovratovich (`ASIACRYPT 2009`) related-key attacks on 14-round `AES-256` (keeping `MMO-AES-256` stopped at `N = 7/14`), whereas Davies–Meyer `DM-AES-256` exposes the key schedule directly to attacker-chosen message differences.
4. **Signer-randomized message hashing (`R -> K_msg`) + message-hash finalization (`0x2 H_MSG_FIN`):**
   - **Requirement:** Every signature MUST derive a fresh per-signature message key `K_msg = H(P, R, 0x1)` from a randomized salt `R` before hashing `M`, and finalize `D_msg` under public key `P` (`0x2 H_MSG_FIN`) before parsing FORS/hypertree indices.
   - **Empirical basis:** Neutralizes chosen-pair and chosen-prefix collisions across every tested family (including `SHA-256` `39/64`, `SHA-1` `80/80`, `MD5` `64/64`, and `MMO-AES` `6/10` Rebound collisions) and shields parsed digest bits from the final round of `D_msg`.
5. **Injective per-target domain & tree-address tweaks (`HRS16`):**
   - **Requirement:** Every domain (`0x1..0xB`), layer, tree index, leaf, chain, and step MUST map injectively into the compression tweak under per-user key `P`.
   - **Empirical basis:** Blocks multi-target preimage sharing across the `~10^9` Merkle/FORS nodes exposed over a key's operational lifetime (`q_s <= 10^9`), as confirmed in both classical red-teaming and our 2D surface-code quantum audit (`BLINCS_WHITEBOX`).
