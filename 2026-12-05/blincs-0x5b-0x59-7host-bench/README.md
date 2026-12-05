# 7-Host Benchmark Archive: BLINCS-128-0x5B & BLINCS-144-0x59 (2026-12-05)

## Question
Measure single-core KeyGen, Sign (64 B..16 MiB), Verify (64 B..16 MiB), and idle-gap Sign/Verify performance for the new **`BLINCS-128-0x5B`** (`6,080 B`, superseding `0x58`) and optimized **`BLINCS-144-0x59`** (`9,712 B`) across all 7 `bench-sigs` measurement hosts (`apple-m6`, `apple-m4`, `x86-9700x`, `x86-epyc-9255`, `x86-icelake`, `x86-avx2`, `arm-vm`) over `blake3-servil-core` `next` (`0.16.0-pre`).

## Commits & Provenance
- `bench-sigs` harness: `devonjonte/bench-sigs@c643189d01b7a33463d659ffaced658edbbdf5ea` (published site at `35ff5104ea046373ffd2352cf81d490737a72c96`)
- `BLINCS-128-0x5B` (`signet`, PR #11): `devonjonte/signet@9c8de5645ba59dd4f6dd89cd6c02b8fa616be6d2` (`b3_tar = 93d3f359b72d3dee8c2ab158216f848407b659333628689cd25012b371746d20`)
- `BLINCS-144-0x59` (`signet144`, PR #9): `devonjonte/signet@5796aaa595a57f35e51aa9bab0b2148cd5fd2183` (`b3_tar = 8379cb5994bd76490293196bfcd382f9d751737d9df90ebf1ed0196aeaf0c7ca`)
- `blake3-servil-core`: `servil-software-factory/BLAKE3@3fb7f9382ceafb10e1f26bbd0f357962970496ed` (`b3_tar = 7c2c34fbbd43d07f4a3471c74acd06f31b86bd479ff934f3b67015a47badf9f8`)

## Command
4 alternating rounds per host (`round = 0..3`, `--when-quiet --batches 8 --batch-ms 120 --idle-batches 12 --layout-pad $((r * 64))`), merged with the 8 unchanged contenders from `2026-12-04-opt-bonsai-cortexm`.

## Headline Verdict (64 B & 1 MiB)
| Host | Scheme | KeyGen | Sign 64 B | Verify 64 B | Sign 1 MiB | Verify 1 MiB |
|---|---|---:|---:|---:|---:|---:|
| Apple M6 | BLINCS-128-0x5B | 67.45 ms | 3.19 ms | 19.93 us | 3.60 ms | 155.35 us |
| Apple M6 | BLINCS-144-0x59 | 87.02 ms | 4.93 ms | 24.15 us | 5.34 ms | 159.71 us |
| Apple M4 | BLINCS-128-0x5B | 76.17 ms | 3.68 ms | 22.21 us | 4.15 ms | 177.35 us |
| Apple M4 | BLINCS-144-0x59 | 99.71 ms | 5.64 ms | 27.11 us | 6.11 ms | 181.53 us |
| Ryzen 7 9700X | BLINCS-128-0x5B | 26.96 ms | 1.24 ms | 14.39 us | 1.43 ms | 74.40 us |
| Ryzen 7 9700X | BLINCS-144-0x59 | 34.18 ms | 1.70 ms | 16.10 us | 1.89 ms | 76.66 us |
| EPYC 9255 | BLINCS-128-0x5B | 33.70 ms | 1.55 ms | 18.17 us | 1.78 ms | 93.96 us |
| EPYC 9255 | BLINCS-144-0x59 | 42.63 ms | 2.13 ms | 20.49 us | 2.36 ms | 96.06 us |
| Xeon Gold 6330 | BLINCS-128-0x5B | 116.08 ms | 5.34 ms | 37.84 us | 6.13 ms | 296.89 us |
| Xeon Gold 6330 | BLINCS-144-0x59 | 149.28 ms | 7.37 ms | 45.35 us | 8.16 ms | 304.04 us |
| 2x EPYC 7443 | BLINCS-128-0x5B | 121.26 ms | 5.46 ms | 26.77 us | 6.10 ms | 237.34 us |
| 2x EPYC 7443 | BLINCS-144-0x59 | 150.40 ms | 7.18 ms | 32.58 us | 7.82 ms | 244.93 us |
| AmpereOne (VM) | BLINCS-128-0x5B | 322.61 ms | 14.65 ms | 57.00 us | 16.78 ms | 722.54 us |
| AmpereOne (VM) | BLINCS-144-0x59 | 402.74 ms | 19.30 ms | 71.08 us | 21.50 ms | 750.19 us |

## Posted
- Live interactive map & PDF: https://devonjonte.github.io/bench-sigs/ (`devonjonte/bench-sigs@35ff5104ea046373ffd2352cf81d490737a72c96`)
- Signet PR #11 (`BLINCS-128-0x5B`): https://github.com/servil-software-factory/signet/pull/11
- Signet PR #9 (`BLINCS-144-0x59`): https://github.com/servil-software-factory/signet/pull/9
