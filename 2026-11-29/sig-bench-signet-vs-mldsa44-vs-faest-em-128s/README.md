# Signet (`BLINCS-48-X`) vs. ML-DSA-44 vs. FAEST-EM-128s (4 Bare-Metal Linux Hosts)

- **Question:** Head-to-head single-core comparison of Signet (`BLINCS-48-X` Draft `0.6.0`) against the newest/best 128-bit parameterizations and fastest native implementations of ML-DSA and FAEST, weighting fixed wire size (signature + public key) alongside latency across message sizes (`64 B` to `16 MiB`) and idle-gap conditions.
- **Contenders:**
  - **Signet (`BLINCS-48-X` Draft `0.6.0`):** `servil-software-factory/signet` (`55a84c5`, `blake3-servil-core = "=0.12.0+45a23f074c04"`). `32 B` pk, `3,990 B` sig (`4,022 B` pk+sig), `32 B` seed.
  - **ML-DSA-44 (FIPS 204, Cat. 2):** `pq-code-package/mldsa-native` `v2.1.0` (`c9999d77599a`, native AVX2/AVX-512 C90 + assembly). `1,312 B` pk, `2,420 B` sig (`3,732 B` pk+sig), `2,560 B` sk (`32 B` seed).
  - **FAEST-EM-128s (FAEST v3.0.0, Cat. 1):** `faest-sign/faest-arch-opt` `v3.0.0` (`1d83309`, native AVX2/AES-NI/VAES + XKCP `eb5244d6b95f`). `32 B` pk, `3,466 B` sig (`3,498 B` pk+sig), `32 B` sk.
- **Method:** 4 alternating fresh-process rounds per host (`--when-quiet --batches 8 --batch-ms 120 --idle-batches 12`, varied stack offsets, 16-key pools, self-verified before timing) via `bench-hashes`'s `clocks` crate on 4 bare-metal Linux hosts (`x86-9700x`, `x86-epyc-9255`, `x86-icelake`, `x86-avx2`).
- **Files:**
  - `sig-bench.map.html` — standalone interactive benchmark map (styled in `bench-hashes`'s visual language)
  - `raw/{x86-9700x,x86-epyc-9255,x86-icelake,x86-avx2}.tsv` — raw per-batch TSV samples with hardware counters
