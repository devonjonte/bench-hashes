# BLAKE3-Servil 0.22.0 (`68559f26`) vs 0.21.0 (`77d512d3`) vs 0.20.0 (`b11ce5e5`) + Commonware 2026.12.0 + `blake3` 1.8.9 + SHA-256 + SHA3-256

Fresh back-to-back quiet measurements across all 7 dedicated timing machines:
- `x86-9700x` (AMD Ryzen 7 9700X, Zen 5 AVX-512, 0.00 CPUs)
- `x86-epyc-9255` (AMD EPYC 9255, Zen 5 AVX-512, 0.00 CPUs)
- `x86-avx2` (2x AMD EPYC 7443, Zen 3 AVX2)
- `x86-icelake` (Intel Xeon Gold 6330, Ice Lake AVX-512, 0.00 CPUs)
- `mac-m6-timing` (Apple M6, SME2)
- `mac-m4-timing` (Apple M4, SME2)
- `zeus` (Windows 11 26100, AMD Ryzen 9 3900X 4xL3 CCX, 0.07 CPUs with Defender, Windows Update, SysMain, and WSearch paused via `bench-turn.ps1`)

Commits:
- `0.22.0` (`v022/`): `BLAKE3:next` `68559f266f3010f9f7e90f4f491039a31b4a64ab` (`--all`)
- `0.21.0` (`v021/`): `77d512d3331694007312f0e87c3eaecec7ee993d`
- `0.20.0` (`v020/`): `b11ce5e5f98016088c3c23edce871816207e6ec9` (`bench-hashes` `e5d040f4`)
- Linux & Windows `bench-hashes`: `ab9a7194` (`blake3 1.8.9`, `commonware-cryptography-blake3 2026.12.0`, `Pipeline::scope`, `hash_blocks_multithreaded`)
- macOS `bench-hashes`: `45f53b34` (`blake3 1.8.7`, `commonware-cryptography-blake3 2026.12.0`, `Pipeline::scope`)

Interactive toggleable maps published live at:
https://devonjonte.github.io/bench-hashes/compare/0.20-0.21-0.22/
