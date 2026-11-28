# Nightly drift check: 45a23f074c04 -> e7645eb3f985

- Host: electric-rhino
- Experiment: `bench=523e5c96126cf9cc2767e50095bf9e2abbf27abf|base=45a23f074c045ba970b00cd1a96d568fee8f7138|target=e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b|cells=all|layouts=default`
- bench-hashes: `523e5c96126cf9cc2767e50095bf9e2abbf27abf`
- BLAKE3-Servil base: `45a23f074c045ba970b00cd1a96d568fee8f7138`
- BLAKE3-Servil target: `e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b`
- Scope: `--cells all` (layouts: default)
- Deciding stage: stage 1 (kept-drift)
- Verdict: **REGRESSION** (exit `1`)

compare: old side: bench 523e5c96126c clean; servil 45a23f074c04 clean
compare: new side: bench 523e5c96126c clean; servil e7645eb3f985 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 5.120 | 5.234 | x1.022 | level | 1 of 4 | - | - | x1.052 | x1.003 | x1.079 |
| blake3-servil-st / solo / OneMessage / 128 B | 3.358 | 3.533 | x1.052 | level | 1 of 4 | - | - | x1.055 | x1.005 | x1.114 |
| blake3-servil-st / solo / OneMessage / 256 B | 2.557 | 2.646 | x1.035 | level | 1 of 4 | - | - | x1.043 | x0.999 | x1.097 |
| blake3-servil-st / solo / OneMessage / 512 B | 1.905 | 1.960 | x1.029 | level | 1 of 4 | - | - | x1.031 | x0.999 | x1.079 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 1.652 | 1.677 | x1.015 | level | 1 of 4 | - | - | x1.017 | x1.000 | x1.057 |
| blake3-servil-st / solo / OneMessage / 1536 B | 1.513 | 1.537 | x1.016 | level | 2 of 4 | - | - | x1.010 | x0.999 | x0.999 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 1.016 | 1.063 | x1.046 | level | 1 of 4 | - | - | x1.030 | x0.999 | x1.002 |
| blake3-servil-st / solo / OneMessage / 2304 B | 1.151 | 1.196 | x1.040 | level | 0 of 4 | - | - | x1.030 | x1.000 | x1.017 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 0.828 | 0.821 | x0.992 | level | 1 of 4 | - | - | x0.993 | x1.002 | x1.023 |
| blake3-servil-st / solo / OneMessage / 3839 B | 0.812 | 0.832 | x1.025 | level | 1 of 4 | - | - | x1.023 | x1.001 | x1.026 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 0.569 | 0.588 | x1.034 | level | 1 of 4 | - | - | x1.029 | x0.998 | x1.030 |
| blake3-servil-st / solo / OneMessage / 4470 B | 0.678 | 0.692 | x1.021 | level | 1 of 4 | - | - | x1.018 | x0.999 | x1.029 |
| blake3-servil-st / solo / OneMessage / 7935 B | 0.655 | 0.610 | x0.931 | level | 3 of 4 | - | - | x0.924 | x1.000 | x1.026 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 0.424 | 0.429 | x1.012 | level | 1 of 4 | - | - | x1.009 | x1.001 | x1.015 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 0.298 | 0.297 | x0.996 | level | 3 of 4 | - | - | x1.002 | x1.001 | x0.979 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 0.194 | 0.197 | x1.014 | level | 2 of 4 | - | - | x1.012 | x1.000 | x1.040 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 0.147 | 0.149 | x1.014 | level | 1 of 4 | - | - | x1.010 | x1.000 | x0.985 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.126 | 0.125 | x0.996 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.997 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.114 | 0.114 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.997 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.103 | 0.103 | x1.000 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.937 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.0977 | 0.0976 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.945 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.0985 | 0.0986 | x1.001 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.983 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.101 | 0.100 | x0.998 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.987 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.0984 | 0.0989 | x1.005 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.010 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.105 | 0.106 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.012 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.115 | 0.115 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.007 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.115 | 0.115 | x1.005 | level | 3 of 4 | - | - | x1.005 | x1.000 | x1.012 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.116 | 0.116 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.011 |
| blake3-servil-st / solo / ManyMessages / 1 | 463.283 | 490.521 | x1.059 | level | 2 of 4 | - | - | x1.032 | x0.944 | x0.931 |
| blake3-servil-st / solo / ManyMessages / 2 | 247.224 | 274.154 | x1.109 | level | 2 of 4 | - | - | x1.078 | x0.995 | x1.055 |
| blake3-servil-st / solo / ManyMessages / 3 | 197.121 | 218.320 | x1.108 | level | 1 of 4 | - | - | x1.085 | x0.995 | x1.048 |
| blake3-servil-st / solo / ManyMessages / 4 | 128.241 | 149.333 | x1.164 | level | 0 of 4 | - | - | x1.125 | x0.995 | x1.049 |
| blake3-servil-st / solo / ManyMessages / 6 | 113.860 | 117.181 | x1.029 | level | 1 of 4 | - | - | x1.050 | x0.993 | x1.042 |
| blake3-servil-st / solo / ManyMessages / 8 | 154.036 | 160.795 | x1.044 | level | 1 of 4 | - | - | x1.033 | x0.991 | x1.026 |
| blake3-servil-st / solo / ManyMessages / 12 | 112.914 | 121.010 | x1.072 | level | 1 of 4 | - | - | x1.060 | x0.994 | x1.030 |
| blake3-servil-st / solo / ManyMessages / 16 | 90.713 | 95.208 | x1.050 | level | 1 of 4 | - | - | x1.038 | x0.997 | x1.028 |
| blake3-servil-st / solo / ManyMessages / 24 | 90.982 | 95.672 | x1.052 | level | 1 of 4 | - | - | x1.047 | x1.001 | x1.019 |
| blake3-servil-st / solo / ManyMessages / 32 | 45.558 | 47.575 | x1.044 | level | 2 of 4 | - | - | x1.035 | x1.002 | x1.025 |
| blake3-servil-st / solo / ManyMessages / 48 | 32.796 | 34.267 | x1.045 | level | 1 of 4 | - | - | x1.032 | x1.002 | x1.019 |
| blake3-servil-st / solo / ManyMessages / 64 | 26.994 | 28.070 | x1.040 | level | 1 of 4 | - | - | x1.028 | x0.997 | x1.042 |
| blake3-servil-st / solo / ManyMessages / 128 | 18.229 | 18.577 | x1.019 | level | 1 of 4 | - | - | x1.013 | x0.998 | x1.027 |
| blake3-servil-st / solo / ManyMessages / 256 | 13.483 | 13.536 | x1.004 | level | 2 of 4 | - | - | x0.999 | x1.001 | x0.941 |
| blake3-servil-st / solo / ManyMessages / 512 | 11.053 | 11.040 | x0.999 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.988 |
| blake3-servil-st / solo / ManyMessages / 1024 | 9.626 | 9.579 | x0.995 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.958 |
| blake3-servil-st / solo / ManyMessages / 2048 | 9.094 | 8.977 | x0.987 | level | 3 of 4 | - | - | x0.988 | x1.000 | x0.899 |
| blake3-servil-st / solo / ManyMessages / 4096 | 8.858 | 8.764 | x0.989 | level | 2 of 4 | - | - | x0.988 | x1.000 | x0.880 |
| blake3-servil-st / solo / ManyMessages / 8192 | 8.206 | 8.195 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.956 |
| blake3-servil-st / solo / ManyMessages / 16384 | 7.862 | 7.848 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.966 |
| blake3-servil-st / solo / ManyMessages / 32768 | 7.899 | 7.895 | x1.000 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 65536 | 7.983 | 7.980 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.001 |
| blake3-servil-st / solo / ManyMessages / 131072 | 8.354 | 8.359 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.001 |
| blake3-servil-st / solo / ManyMessages / 262144 | 8.767 | 8.799 | x1.004 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.007 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 1839.504 | 1869.426 | x1.016 | level | 0 of 4 | - | - | x1.015 | x1.000 | x0.994 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 664.436 | 673.519 | x1.014 | level | 1 of 4 | - | - | x1.013 | x1.000 | x0.979 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 561.372 | 560.314 | x0.998 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.964 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 518.107 | 517.481 | x0.999 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.980 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 3.018 | 3.055 | x1.012 | level | 1 of 4 | - | - | x1.004 | x0.997 | x0.996 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 2.129 | 2.125 | x0.998 | level | 1 of 4 | - | - | x1.004 | x0.998 | x0.513 |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 1.770 | 1.777 | x1.004 | level | 1 of 4 | - | - | x1.002 | x0.999 | x0.747 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 1.633 | 1.652 | x1.012 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.248 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 1.536 | 1.539 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.692 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 1.192 | 1.175 | x0.986 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.962 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 0.863 | 0.862 | x0.999 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.689 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 0.966 | 0.963 | x0.997 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.101 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 0.627 | 0.626 | x0.998 | level | 2 of 4 | - | - | x1.002 | x1.000 | x2.431 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 0.512 | 0.510 | x0.996 | level | 2 of 4 | - | - | x0.991 | x1.000 | x0.302 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 0.465 | 0.476 | x1.024 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.259 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 0.580 | 0.588 | x1.014 | level | 0 of 4 | - | - | x1.001 | x1.000 | x1.041 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 0.299 | 0.299 | x1.000 | level | 1 of 4 | - | - | x0.989 | x1.000 | x1.196 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 0.274 | 0.278 | x1.015 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.520 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 0.155 | 0.157 | x1.014 | level | 1 of 4 | - | - | x0.997 | x1.000 | x1.172 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 0.108 | 0.109 | x1.011 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.940 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.0987 | 0.0985 | x0.997 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.227 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.0938 | 0.0936 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.642 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.0928 | 0.0919 | x0.990 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.574 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.0972 | 0.0967 | x0.995 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.023 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.0947 | 0.0942 | x0.994 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.999 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.0882 | 0.0881 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.963 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.0871 | 0.0869 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.956 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.0871 | 0.0869 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.942 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.0882 | 0.0876 | x0.993 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.937 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.114 | 0.115 | x1.005 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.013 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.115 | 0.116 | x1.004 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.011 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.116 | 0.116 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.008 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 209.469 | 204.884 | x0.978 | level | 3 of 4 | - | - | x0.989 | x0.946 | x1.207 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 104.522 | 105.388 | x1.008 | level | 2 of 4 | - | - | x1.002 | x1.002 | x0.866 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 90.918 | 91.494 | x1.006 | level | 2 of 4 | - | - | x0.995 | x1.002 | x1.149 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 53.756 | 53.087 | x0.988 | level | 2 of 4 | - | - | x1.001 | x1.003 | x0.882 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 51.160 | 51.020 | x0.997 | level | 1 of 4 | - | - | x0.998 | x1.003 | x0.881 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 33.225 | 33.354 | x1.004 | level | 1 of 4 | - | - | x0.997 | x1.003 | x1.262 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 31.404 | 31.396 | x1.000 | level | 2 of 4 | - | - | x0.998 | x1.001 | x1.258 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 18.476 | 18.205 | x0.985 | level | 3 of 4 | - | - | x0.997 | x1.003 | x2.473 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 17.137 | 17.013 | x0.993 | level | 1 of 4 | - | - | x0.996 | x1.002 | x0.965 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 13.119 | 12.995 | x0.991 | level | 3 of 4 | - | - | x0.992 | x1.001 | x0.654 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 11.487 | 11.451 | x0.997 | level | 2 of 4 | - | - | x0.994 | x1.001 | x0.539 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 10.570 | 10.566 | x1.000 | level | 2 of 4 | - | - | x1.002 | x1.001 | x2.943 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 9.460 | 9.309 | x0.984 | level | 4 of 4 | - | - | x0.993 | x1.000 | x0.729 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 8.887 | 8.808 | x0.991 | level | 3 of 4 | - | - | x1.004 | x1.001 | x1.607 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 8.400 | 8.441 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.219 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 8.212 | 8.165 | x0.994 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.971 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 8.012 | 8.061 | x1.006 | level | 1 of 4 | - | - | x0.996 | x1.000 | x0.755 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 7.972 | 8.034 | x1.008 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.832 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 8.201 | 8.256 | x1.007 | level | 1 of 4 | - | - | x0.998 | x1.000 | x0.962 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 7.893 | 7.935 | x1.005 | level | 0 of 4 | - | - | x1.000 | x1.000 | x1.042 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 7.488 | 7.495 | x1.001 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.106 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 7.431 | 7.443 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.095 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 7.446 | 7.457 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.169 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 8.008 | 8.035 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.066 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 3.071 | 3.147 | x1.025 | level | 1 of 4 | - | - | x1.001 | x0.997 | x0.960 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 2.138 | 2.128 | x0.995 | level | 3 of 4 | - | - | x1.000 | x0.998 | x0.302 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.722 | 1.697 | x0.986 | level | 3 of 4 | - | - | x1.002 | x0.999 | x1.029 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.462 | 1.463 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | - |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.347 | 1.349 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 1.016 | 1.018 | x1.002 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.218 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.730 | 0.731 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.039 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.814 | 0.811 | x0.997 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.898 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.523 | 0.523 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.002 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.425 | 0.426 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.708 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.390 | 0.390 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.069 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.482 | 0.482 | x1.000 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.481 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.245 | 0.241 | x0.984 | level | 3 of 4 | - | - | x0.988 | x1.000 | x1.458 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.223 | 0.226 | x1.011 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.842 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.129 | 0.126 | x0.976 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.570 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.0880 | 0.0884 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.723 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.0812 | 0.0813 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.996 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.0778 | 0.0779 | x1.002 | level | 0 of 4 | - | - | x1.001 | x1.000 | x0.709 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.0777 | 0.0782 | x1.006 | level | 1 of 4 | - | - | x1.005 | x1.000 | x0.562 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.0841 | 0.0841 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.044 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.0868 | 0.0872 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.026 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.0874 | 0.0876 | x1.002 | level | 1 of 4 | - | - | x1.004 | x1.000 | x0.995 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.0873 | 0.0877 | x1.004 | level | 0 of 4 | - | - | x1.003 | x1.000 | x0.976 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.0872 | 0.0874 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.964 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.0881 | 0.0880 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.980 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.114 | 0.115 | x1.008 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.115 | 0.116 | x1.006 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.014 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.116 | 0.116 | x1.003 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.012 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 209.551 | 205.602 | x0.981 | level | 3 of 4 | - | - | x0.991 | x0.948 | x1.142 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 104.725 | 104.280 | x0.996 | level | 3 of 4 | - | - | x0.999 | x1.002 | x3.698 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 91.803 | 90.998 | x0.991 | level | 3 of 4 | - | - | x0.998 | x1.002 | x2.768 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 52.981 | 52.470 | x0.990 | level | 4 of 4 | - | - | x0.997 | x1.003 | x0.784 |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 45.956 | 45.573 | x0.992 | level | 4 of 4 | - | - | x0.995 | x1.003 | x1.607 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 28.389 | 28.497 | x1.004 | level | 2 of 4 | - | - | x1.001 | x1.003 | x2.572 |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 26.135 | 25.587 | x0.979 | level | 4 of 4 | - | - | x0.998 | x1.002 | x0.671 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 14.738 | 14.635 | x0.993 | level | 4 of 4 | - | - | x0.997 | x1.002 | x0.673 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 13.742 | 13.695 | x0.997 | level | 3 of 4 | - | - | x0.996 | x1.002 | x1.943 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 10.549 | 10.504 | x0.996 | level | 2 of 4 | - | - | x1.000 | x1.001 | x0.676 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 9.161 | 9.208 | x1.005 | level | 3 of 4 | - | - | x1.000 | x1.001 | x0.678 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 8.525 | 8.426 | x0.988 | level | 4 of 4 | - | - | x0.996 | x1.001 | x0.761 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 7.489 | 7.455 | x0.995 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.892 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 7.036 | 7.107 | x1.010 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.722 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 6.808 | 6.849 | x1.006 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.438 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 6.690 | 6.690 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.910 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 6.658 | 6.674 | x1.002 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.065 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 6.820 | 6.830 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.864 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 7.263 | 7.266 | x1.001 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 7.411 | 7.424 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.087 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 7.488 | 7.502 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.141 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 7.447 | 7.463 | x1.002 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.087 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 7.448 | 7.460 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.108 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 7.997 | 8.026 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.062 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.950 | 0.945 | x0.995 | level | 3 of 4 | x0.995 | - | x0.999 | x0.989 | x0.921 |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 1.082 | 1.079 | x0.997 | level | 4 of 4 | x0.997 | - | x0.998 | x0.994 | x0.976 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 1.155 | 1.154 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x0.997 | x0.596 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 1.190 | 1.189 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.998 | x0.600 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 1.213 | 1.213 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.999 | x0.894 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.555 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.114 | 0.114 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.924 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.0808 | 0.0809 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.000 | x2.428 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.0825 | 0.0827 | x1.002 | level | 1 of 4 | x1.003 | - | x1.003 | x1.000 | x0.713 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.0840 | 0.0846 | x1.008 | level | 0 of 4 | x1.008 | - | x1.007 | x1.000 | x1.119 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.0854 | 0.0856 | x1.003 | level | 0 of 4 | x1.003 | - | x1.002 | x1.000 | x0.935 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.0854 | 0.0856 | x1.002 | level | 2 of 4 | x1.002 | - | x1.003 | x1.000 | x1.056 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.0978 | 0.0981 | x1.004 | level | 1 of 4 | x1.004 | - | x0.997 | x1.000 | x0.989 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 7.580 | 7.525 | x0.993 | level | 4 of 4 | x0.993 | - | x0.992 | x1.002 | x0.615 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 6.647 | 6.648 | x1.000 | level | 2 of 4 | x1.000 | - | x1.001 | x1.001 | x0.790 |
| blake3-servil-st / solo / ContinuousBatches / 256 | 6.617 | 6.604 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x0.384 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 7.031 | 7.032 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.000 | x1.225 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 6.808 | 6.806 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x1.000 | x0.376 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 7.639 | 7.654 | x1.002 | level | 1 of 4 | x1.002 | - | x1.003 | x1.000 | x1.249 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 7.660 | 7.650 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.942 |
| blake3-servil-st / solo / LentMessages / 64 B | 0.950 | 0.945 | x0.995 | level | 3 of 4 | x0.995 | - | x0.999 | x0.989 | x0.921 |
| blake3-servil-st / solo / LentMessages / 128 B | 1.082 | 1.079 | x0.997 | level | 4 of 4 | x0.997 | - | x0.998 | x0.994 | x0.976 |
| blake3-servil-st / solo / LentMessages / 256 B | 1.155 | 1.154 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x0.997 | x0.596 |
| blake3-servil-st / solo / LentMessages / 512 B | 1.190 | 1.189 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.998 | x0.600 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 1.213 | 1.213 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.999 | x0.894 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.555 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.114 | 0.114 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.924 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.0808 | 0.0809 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.000 | x2.428 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.0759 | 0.0761 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.000 | x0.849 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.0858 | 0.0863 | x1.006 | level | 1 of 4 | x1.005 | - | x1.006 | x1.000 | x1.191 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.0863 | 0.0860 | x0.997 | level | 3 of 4 | x0.997 | - | x0.998 | x1.000 | x0.998 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.0914 | 0.0915 | x1.001 | level | 2 of 4 | x1.001 | - | x1.003 | x1.000 | x1.015 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.117 | 0.118 | x1.007 | level | 2 of 4 | x1.003 | - | x1.003 | x1.000 | x0.986 |
| blake3-servil-st / solo / Interleaved / 256 | 0.136 | 0.137 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x1.005 |
| blake3-servil-st / solo / Collection / git objects | 0.0981 | 0.0986 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.000 | x1.005 |
| blake3-servil-st / solo / Collection / Nix files | 0.0894 | 0.0892 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.000 | x1.001 |
| blake3-servil-st / solo / LentBatches / 16 | 7.580 | 7.525 | x0.993 | level | 4 of 4 | x0.993 | - | x0.992 | x1.002 | x0.615 |
| blake3-servil-st / solo / LentBatches / 64 | 6.647 | 6.648 | x1.000 | level | 2 of 4 | x1.000 | - | x1.001 | x1.001 | x0.790 |
| blake3-servil-st / solo / LentBatches / 256 | 6.617 | 6.604 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x0.384 |
| blake3-servil-st / solo / LentBatches / 1024 | 7.031 | 7.032 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.000 | x1.225 |
| blake3-servil-st / solo / LentBatches / 4096 | 6.808 | 6.806 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x1.000 | x0.376 |
| blake3-servil-st / solo / LentBatches / 16384 | 7.639 | 7.654 | x1.002 | level | 1 of 4 | x1.002 | - | x1.003 | x1.000 | x1.249 |
| blake3-servil-st / solo / LentBatches / 65536 | 7.660 | 7.650 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.942 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.135 | 0.136 | x1.007 | level | 0 of 4 | x1.007 | - | x1.008 | x1.001 | x1.067 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.146 | 0.147 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.001 | x0.997 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.124 | 0.123 | x0.996 | level | 3 of 4 | x0.996 | - | x0.996 | x1.000 | x0.568 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.134 | 0.135 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.000 | x1.615 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.133 | 0.133 | x1.001 | level | 1 of 4 | x1.001 | - | x1.000 | x1.000 | x0.990 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.141 | 0.141 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x0.993 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.151 | 0.151 | x0.999 | level | 1 of 4 | x0.999 | - | x1.001 | x1.000 | x0.983 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 0.385 | 0.385 | x1.000 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x1.027 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 0.420 | 0.419 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x1.000 | x0.939 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 0.809 | 0.806 | x0.996 | level | 3 of 4 | x0.996 | - | x0.995 | x1.000 | x0.962 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.269 | 0.268 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.855 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.298 | 0.296 | x0.994 | level | 4 of 4 | x0.994 | - | x0.996 | x1.000 | x0.892 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.241 | 0.243 | x1.010 | level | 0 of 4 | - | - | x1.011 | x1.009 | x0.989 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.229 | 0.230 | x1.003 | level | 2 of 4 | - | - | x1.003 | x1.000 | x0.999 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.208 | 0.207 | x0.995 | level | 3 of 4 | - | - | x0.996 | x1.001 | x1.009 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.191 | 0.189 | x0.987 | level | 4 of 4 | - | - | x0.987 | x1.000 | x1.003 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.204 | 0.203 | x0.993 | level | 3 of 4 | - | - | x0.995 | x1.000 | x1.023 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.189 | 0.188 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.000 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.105 | 0.105 | x1.002 | level | 1 of 4 | x1.002 | - | x1.001 | x1.000 | x1.007 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.106 | 0.106 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x1.026 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 2 of 4 | x0.999 | - | x1.001 | x1.000 | x0.964 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 5.976 | 6.640 | x1.111 | level | 0 of 4 | - | - | x1.068 | x1.001 | x1.094 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 1.890 | 1.958 | x1.036 | level | 1 of 4 | - | - | x1.038 | x0.995 | x1.036 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 0.619 | 0.633 | x1.022 | level | 1 of 4 | - | - | x1.016 | x0.999 | x1.005 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.016 | 1.017 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.714 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 1.247 | 1.248 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x0.999 | x1.017 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.364 | 0.365 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x0.988 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.954 | 0.954 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.989 | x1.128 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.661 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.0825 | 0.0826 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x0.946 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.912 | 0.912 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x0.988 | x1.233 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.353 | 0.353 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.115 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.0697 | 0.0691 | x0.991 | level | 3 of 4 | x0.991 | - | x0.991 | x1.000 | x0.860 |
| blake3-servil-mt / solo / OneMessage / 64 B | 5.698 | 5.588 | x0.981 | level | 2 of 4 | - | - | x1.012 | x1.003 | x1.090 |
| blake3-servil-mt / solo / OneMessage / 128 B | 3.619 | 3.796 | x1.049 | level | 1 of 4 | - | - | x1.054 | x1.000 | x1.123 |
| blake3-servil-mt / solo / OneMessage / 256 B | 2.616 | 2.761 | x1.055 | level | 0 of 4 | - | - | x1.065 | x0.997 | x1.084 |
| blake3-servil-mt / solo / OneMessage / 512 B | 1.978 | 2.017 | x1.020 | level | 2 of 4 | - | - | x1.027 | x1.001 | x1.087 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 1.659 | 1.704 | x1.027 | level | 1 of 4 | - | - | x1.031 | x0.997 | x1.060 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 1.553 | 1.572 | x1.012 | level | 1 of 4 | - | - | x1.012 | x0.999 | x0.988 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 1.053 | 1.074 | x1.021 | level | 1 of 4 | - | - | x1.014 | x1.003 | x0.987 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 1.164 | 1.198 | x1.030 | level | 0 of 4 | - | - | x1.029 | x1.001 | x1.015 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 0.842 | 0.832 | x0.988 | level | 1 of 4 | - | - | x0.987 | x1.003 | x1.026 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 0.827 | 0.847 | x1.024 | level | 1 of 4 | - | - | x1.016 | x0.997 | x1.025 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 0.574 | 0.594 | x1.035 | level | 1 of 4 | - | - | x1.029 | x1.000 | x1.035 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 0.691 | 0.704 | x1.019 | level | 1 of 4 | - | - | x1.018 | x0.999 | x1.020 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 0.658 | 0.606 | x0.921 | level | 2 of 4 | - | - | x0.924 | x0.999 | x1.013 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 0.436 | 0.437 | x1.004 | level | 1 of 4 | - | - | x0.998 | x0.999 | x1.011 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 0.299 | 0.294 | x0.982 | level | 3 of 4 | - | - | x0.982 | x1.000 | x0.984 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 0.196 | 0.197 | x1.008 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.001 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 0.146 | 0.147 | x1.008 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.125 | 0.125 | x1.004 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.003 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.114 | 0.114 | x1.001 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.001 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.0691 | 0.0679 | x0.982 | level | 3 of 4 | - | - | x0.983 | x1.040 | x1.019 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.0530 | 0.0523 | x0.987 | level | 3 of 4 | - | - | x0.989 | x1.016 | x0.995 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.0651 | 0.0650 | x0.998 | level | 3 of 4 | - | - | x1.001 | x1.010 | x0.995 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.0714 | 0.0711 | x0.996 | level | 4 of 4 | - | - | x0.999 | x1.027 | x0.996 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.0427 | 0.0420 | x0.984 | level | 4 of 4 | - | - | x0.989 | x1.008 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.0700 | 0.0694 | x0.991 | level | 4 of 4 | - | - | x0.992 | x1.007 | x1.000 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.0364 | 0.0365 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.003 | x1.022 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.0343 | 0.0342 | x0.998 | level | 2 of 4 | - | - | x0.999 | x0.994 | x1.001 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.0352 | 0.0355 | x1.008 | level | 1 of 4 | - | - | x1.009 | x1.009 | x1.016 |
| blake3-servil-mt / solo / ManyMessages / 1 | 517.778 | 491.482 | x0.949 | level | 3 of 4 | - | - | x0.950 | x0.943 | x0.912 |
| blake3-servil-mt / solo / ManyMessages / 2 | 257.784 | 285.396 | x1.107 | level | 1 of 4 | - | - | x1.091 | x0.998 | x1.048 |
| blake3-servil-mt / solo / ManyMessages / 3 | 206.072 | 229.914 | x1.116 | level | 1 of 4 | - | - | x1.104 | x0.998 | x1.073 |
| blake3-servil-mt / solo / ManyMessages / 4 | 140.954 | 153.713 | x1.091 | level | 1 of 4 | - | - | x1.082 | x0.998 | x1.057 |
| blake3-servil-mt / solo / ManyMessages / 6 | 113.122 | 120.745 | x1.067 | level | 0 of 4 | - | - | x1.068 | x0.993 | x1.049 |
| blake3-servil-mt / solo / ManyMessages / 8 | 156.310 | 167.343 | x1.071 | level | 1 of 4 | - | - | x1.066 | x0.992 | x1.039 |
| blake3-servil-mt / solo / ManyMessages / 12 | 117.377 | 124.875 | x1.064 | level | 2 of 4 | - | - | x1.059 | x0.998 | x1.022 |
| blake3-servil-mt / solo / ManyMessages / 16 | 91.647 | 94.892 | x1.035 | level | 1 of 4 | - | - | x1.027 | x0.995 | x1.029 |
| blake3-servil-mt / solo / ManyMessages / 24 | 90.530 | 97.430 | x1.076 | level | 0 of 4 | - | - | x1.069 | x1.001 | x1.022 |
| blake3-servil-mt / solo / ManyMessages / 32 | 46.748 | 49.041 | x1.049 | level | 1 of 4 | - | - | x1.048 | x0.999 | x1.024 |
| blake3-servil-mt / solo / ManyMessages / 48 | 33.569 | 35.285 | x1.051 | level | 1 of 4 | - | - | x1.044 | x1.001 | x1.020 |
| blake3-servil-mt / solo / ManyMessages / 64 | 27.442 | 28.227 | x1.029 | level | 1 of 4 | - | - | x1.016 | x0.998 | x1.035 |
| blake3-servil-mt / solo / ManyMessages / 128 | 19.063 | 18.981 | x0.996 | level | 2 of 4 | - | - | x0.992 | x0.999 | x1.004 |
| blake3-servil-mt / solo / ManyMessages / 256 | 13.661 | 13.596 | x0.995 | level | 2 of 4 | - | - | x0.992 | x1.000 | x0.963 |
| blake3-servil-mt / solo / ManyMessages / 512 | 11.070 | 11.120 | x1.004 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.975 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 9.716 | 9.604 | x0.988 | level | 3 of 4 | - | - | x0.986 | x1.000 | x0.938 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 9.059 | 9.101 | x1.005 | level | 2 of 4 | - | - | x1.003 | x1.000 | x0.890 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 8.840 | 8.785 | x0.994 | level | 2 of 4 | - | - | x0.992 | x1.000 | x0.910 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 3.786 | 3.830 | x1.012 | level | 1 of 4 | - | - | x1.030 | x1.073 | x0.999 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 3.087 | 3.015 | x0.977 | level | 4 of 4 | - | - | x0.983 | x1.026 | x0.995 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 2.765 | 2.705 | x0.978 | level | 4 of 4 | - | - | x0.984 | x1.028 | x1.001 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 2.932 | 2.562 | x0.874 | level | 3 of 4 | - | - | x0.874 | x1.059 | x0.931 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 4.529 | 4.486 | x0.991 | level | 2 of 4 | - | - | x0.990 | x0.997 | x1.003 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 4.664 | 4.643 | x0.996 | level | 4 of 4 | - | - | x0.995 | x1.008 | x0.997 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 1854.698 | 1872.596 | x1.010 | level | 0 of 4 | - | - | x1.006 | x1.000 | x0.987 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 670.621 | 676.098 | x1.008 | level | 1 of 4 | - | - | x1.008 | x1.000 | x0.971 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 560.834 | 563.418 | x1.005 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.002 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 281.389 | 273.818 | x0.973 | level | 3 of 4 | - | - | x0.981 | x1.035 | x0.991 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 3.044 | 3.136 | x1.030 | level | 0 of 4 | - | - | x1.009 | x0.998 | x1.055 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 2.155 | 2.140 | x0.993 | level | 3 of 4 | - | - | x1.001 | x0.998 | x0.545 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 1.762 | 1.779 | x1.010 | level | 0 of 4 | - | - | x1.002 | x0.999 | x1.002 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 1.619 | 1.642 | x1.014 | level | 0 of 4 | - | - | x1.004 | x1.000 | x1.396 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 1.536 | 1.539 | x1.002 | level | 0 of 4 | - | - | x1.001 | x1.000 | x1.075 |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 1.188 | 1.182 | x0.995 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.591 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 0.865 | 0.863 | x0.997 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.404 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 0.967 | 0.964 | x0.997 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.036 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 0.627 | 0.623 | x0.993 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.685 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 0.512 | 0.509 | x0.994 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.370 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 0.466 | 0.471 | x1.010 | level | 1 of 4 | - | - | x0.997 | x1.000 | x0.762 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 0.582 | 0.586 | x1.008 | level | 1 of 4 | - | - | x0.997 | x1.000 | x1.072 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 0.298 | 0.299 | x1.003 | level | 2 of 4 | - | - | x0.990 | x1.000 | x1.731 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 0.274 | 0.277 | x1.012 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.949 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 0.154 | 0.156 | x1.009 | level | 0 of 4 | - | - | x1.000 | x1.000 | x0.884 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 0.109 | 0.109 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.754 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.0984 | 0.0987 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.466 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.0939 | 0.0938 | x0.999 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.526 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.0927 | 0.0919 | x0.992 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.533 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.0629 | 0.0621 | x0.987 | level | 3 of 4 | - | - | x1.005 | x1.012 | x1.035 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.0575 | 0.0553 | x0.961 | level | 3 of 4 | - | - | x0.965 | x1.000 | x1.001 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.0508 | 0.0612 | x1.206 | level | 1 of 4 | - | - | x1.204 | x0.899 | x0.999 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.0483 | 0.0605 | x1.252 | level | 1 of 4 | - | - | x1.259 | x0.941 | x0.997 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.0590 | 0.0592 | x1.004 | level | 1 of 4 | - | - | x1.007 | x1.012 | x0.976 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.0660 | 0.0666 | x1.010 | level | 0 of 4 | - | - | x1.010 | x1.006 | x0.980 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.0326 | 0.0326 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.004 | x0.980 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.0341 | 0.0340 | x0.998 | level | 3 of 4 | - | - | x0.998 | x0.997 | x0.993 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.0335 | 0.0337 | x1.006 | level | 0 of 4 | - | - | x1.006 | x1.006 | x1.006 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 208.063 | 204.358 | x0.982 | level | 3 of 4 | - | - | x0.988 | x0.947 | x1.347 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 106.199 | 106.111 | x0.999 | level | 2 of 4 | - | - | x1.002 | x1.002 | x0.901 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 91.559 | 89.878 | x0.982 | level | 3 of 4 | - | - | x0.998 | x1.002 | x1.059 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 54.423 | 54.178 | x0.995 | level | 1 of 4 | - | - | x1.002 | x1.003 | x0.998 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 51.414 | 50.815 | x0.988 | level | 3 of 4 | - | - | x0.999 | x1.003 | x0.760 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 33.453 | 34.299 | x1.025 | level | 1 of 4 | - | - | x0.993 | x1.003 | x0.531 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 31.588 | 31.582 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.860 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 18.633 | 18.357 | x0.985 | level | 4 of 4 | - | - | x0.998 | x1.003 | x1.992 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 17.195 | 17.091 | x0.994 | level | 3 of 4 | - | - | x0.992 | x1.001 | x0.318 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 13.097 | 13.058 | x0.997 | level | 2 of 4 | - | - | x0.995 | x1.001 | x0.671 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 11.465 | 11.470 | x1.000 | level | 1 of 4 | - | - | x0.999 | x1.001 | x0.735 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 10.640 | 10.614 | x0.997 | level | 2 of 4 | - | - | x0.999 | x1.001 | x1.611 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 9.416 | 9.389 | x0.997 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.498 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 8.783 | 8.818 | x1.004 | level | 3 of 4 | - | - | x1.005 | x1.000 | x1.390 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 8.382 | 8.443 | x1.007 | level | 2 of 4 | - | - | x1.007 | x1.000 | x2.033 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 8.213 | 8.161 | x0.994 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.861 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 7.968 | 8.046 | x1.010 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.724 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 7.953 | 8.042 | x1.011 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.853 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 3.559 | 3.480 | x0.978 | level | 2 of 4 | - | - | x0.977 | x1.024 | x1.011 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 3.331 | 3.219 | x0.966 | level | 2 of 4 | - | - | x0.958 | x0.986 | x1.003 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 2.899 | 2.758 | x0.951 | level | 3 of 4 | - | - | x0.953 | x1.010 | x1.024 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 2.830 | 2.744 | x0.970 | level | 3 of 4 | - | - | x0.969 | x1.002 | x1.007 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 4.151 | 4.124 | x0.993 | level | 4 of 4 | - | - | x0.994 | x1.003 | x1.032 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 4.186 | 4.209 | x1.005 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.010 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 3.133 | 3.067 | x0.979 | level | 4 of 4 | - | - | x0.997 | x0.998 | x0.954 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 2.155 | 2.127 | x0.987 | level | 4 of 4 | - | - | x1.000 | x0.998 | x0.557 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.702 | 1.697 | x0.997 | level | 3 of 4 | - | - | x1.000 | x0.999 | x1.093 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.465 | 1.463 | x0.998 | level | 2 of 4 | - | - | x1.001 | x1.000 | x3.650 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.349 | 1.351 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.738 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 1.012 | 1.012 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.717 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.731 | 0.731 | x1.000 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.286 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 0.814 | 0.812 | x0.998 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.809 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.525 | 0.524 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.221 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.426 | 0.426 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.461 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.393 | 0.390 | x0.994 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.901 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.484 | 0.482 | x0.995 | level | 4 of 4 | - | - | x0.999 | x1.000 | x1.340 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.244 | 0.241 | x0.986 | level | 3 of 4 | - | - | x0.987 | x1.000 | x2.595 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.225 | 0.225 | x1.003 | level | 1 of 4 | - | - | x1.004 | x1.000 | x4.155 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.126 | 0.126 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.502 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.0882 | 0.0885 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.202 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.0813 | 0.0814 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.676 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.0781 | 0.0779 | x0.998 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.647 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.0777 | 0.0779 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.536 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.0581 | 0.0570 | x0.981 | level | 3 of 4 | - | - | x0.980 | x1.049 | x1.011 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.0480 | 0.0500 | x1.041 | level | 1 of 4 | - | - | x1.045 | x0.992 | x1.001 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.0468 | 0.0713 | x1.524 | slower | 0 of 4 | - | - | x1.533 | x0.802 | x1.049 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.0477 | 0.0731 | x1.531 | slower | 0 of 4 | - | - | x1.532 | x0.834 | x1.028 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.0491 | 0.0549 | x1.117 | level | 2 of 4 | - | - | x1.120 | x0.973 | x0.996 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.0636 | 0.0671 | x1.055 | level | 0 of 4 | - | - | x1.056 | x0.983 | x1.027 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.0316 | 0.0317 | x1.004 | level | 0 of 4 | - | - | x1.004 | x1.000 | x0.994 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.0333 | 0.0333 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.003 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.0331 | 0.0334 | x1.006 | level | 0 of 4 | - | - | x1.007 | x1.007 | x1.009 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 209.098 | 204.112 | x0.976 | level | 4 of 4 | - | - | x0.988 | x0.948 | x1.087 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 105.858 | 106.003 | x1.001 | level | 3 of 4 | - | - | x1.000 | x1.002 | x1.048 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 92.974 | 91.136 | x0.980 | level | 3 of 4 | - | - | x0.997 | x1.002 | x1.212 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 53.565 | 52.682 | x0.984 | level | 4 of 4 | - | - | x0.996 | x1.003 | x0.499 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 46.181 | 46.104 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.003 | x1.223 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 28.735 | 28.411 | x0.989 | level | 3 of 4 | - | - | x0.997 | x1.003 | x1.465 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 25.927 | 25.753 | x0.993 | level | 1 of 4 | - | - | x1.000 | x1.002 | x0.758 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 14.838 | 14.813 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.002 | x0.741 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 13.749 | 13.704 | x0.997 | level | 3 of 4 | - | - | x1.000 | x1.002 | x1.058 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 10.585 | 10.541 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.001 | x0.907 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 9.197 | 9.161 | x0.996 | level | 4 of 4 | - | - | x0.998 | x1.001 | x0.499 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 8.472 | 8.444 | x0.997 | level | 3 of 4 | - | - | x0.999 | x1.001 | x1.138 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 7.449 | 7.450 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.090 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 7.073 | 7.062 | x0.998 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.086 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 6.810 | 6.826 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.404 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 6.710 | 6.722 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.370 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 6.632 | 6.655 | x1.004 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.260 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 6.733 | 6.764 | x1.005 | level | 2 of 4 | - | - | x1.004 | x1.000 | x0.932 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 3.297 | 3.168 | x0.961 | level | 4 of 4 | - | - | x0.980 | x1.057 | x0.986 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 2.855 | 2.807 | x0.983 | level | 3 of 4 | - | - | x0.997 | x1.036 | x1.009 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 2.633 | 2.626 | x0.997 | level | 2 of 4 | - | - | x1.003 | x1.028 | x1.021 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 2.715 | 2.396 | x0.883 | level | 1 of 4 | - | - | x0.883 | x1.039 | x0.978 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 4.148 | 4.164 | x1.004 | level | 2 of 4 | - | - | x1.004 | x1.001 | x1.022 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 4.211 | 4.233 | x1.005 | level | 0 of 4 | - | - | x1.006 | x1.003 | x1.014 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 0.411 | 0.413 | x1.004 | level | 2 of 4 | x1.004 | - | x1.003 | x1.000 | x1.020 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.224 | 0.216 | x0.961 | level | 2 of 4 | x0.966 | - | x0.977 | x1.000 | x1.203 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.115 | 0.118 | x1.023 | level | 1 of 4 | x1.003 | - | x1.022 | x1.000 | x0.953 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.0615 | 0.0655 | x1.066 | level | 0 of 4 | x1.036 | - | x1.065 | x1.000 | x0.983 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.0513 | 0.0507 | x0.989 | level | 1 of 4 | x0.978 | - | x0.990 | x1.000 | x1.030 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0447 | 0.0447 | x1.001 | level | 2 of 4 | x1.006 | - | x1.005 | x0.998 | x1.014 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0363 | 0.0364 | x1.002 | level | 2 of 4 | x0.986 | - | x1.005 | x1.000 | x1.022 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0336 | 0.0332 | x0.986 | level | 2 of 4 | x0.999 | - | x0.986 | x1.000 | x0.997 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0340 | 0.0331 | x0.971 | level | 2 of 4 | x0.982 | - | x0.971 | x1.000 | x1.023 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0300 | 0.0297 | x0.990 | level | 4 of 4 | x1.018 | - | x0.990 | x1.000 | x1.000 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0308 | 0.0310 | x1.006 | level | 3 of 4 | x1.054 | - | x1.005 | x1.000 | x1.002 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0317 | 0.0313 | x0.986 | level | 3 of 4 | x0.996 | - | x0.986 | x1.000 | x1.016 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.0361 | 0.0369 | x1.022 | level | 1 of 4 | x1.013 | - | x1.021 | x1.000 | x0.998 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 3.699 | 3.630 | x0.981 | level | 3 of 4 | x1.047 | - | x0.981 | x1.000 | x1.041 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 2.408 | 2.333 | x0.969 | level | 2 of 4 | x0.992 | - | x0.969 | x1.000 | x1.062 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 2.707 | 2.674 | x0.988 | level | 3 of 4 | x0.985 | - | x1.005 | x1.000 | x1.046 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 2.395 | 2.453 | x1.024 | level | 1 of 4 | x1.031 | - | x1.016 | x1.000 | x0.983 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 2.554 | 2.530 | x0.990 | level | 3 of 4 | x0.980 | - | x0.997 | x1.000 | x1.021 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 2.526 | 2.497 | x0.989 | level | 2 of 4 | x0.998 | - | x0.981 | x0.994 | x0.984 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 3.046 | 3.115 | x1.022 | level | 3 of 4 | x1.009 | - | x1.023 | x1.008 | x0.969 |
| blake3-servil-mt / solo / LentMessages / 64 B | 0.941 | 0.940 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x0.990 | x0.958 |
| blake3-servil-mt / solo / LentMessages / 128 B | 1.081 | 1.081 | x0.999 | level | 1 of 4 | x1.000 | - | x1.000 | x0.994 | x0.293 |
| blake3-servil-mt / solo / LentMessages / 256 B | 1.154 | 1.154 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.997 | x0.424 |
| blake3-servil-mt / solo / LentMessages / 512 B | 1.189 | 1.190 | x1.001 | level | 0 of 4 | x1.001 | - | x1.000 | x0.998 | x2.156 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 1.212 | 1.212 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.999 | x0.834 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.922 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.114 | 0.114 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x1.000 | x2.099 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.0808 | 0.0808 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x1.087 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.0758 | 0.0761 | x1.004 | level | 0 of 4 | x1.004 | - | x1.003 | x1.000 | x0.550 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.0465 | 0.0459 | x0.988 | level | 3 of 4 | x0.982 | - | x0.989 | x0.997 | x1.001 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.0393 | 0.0389 | x0.990 | level | 4 of 4 | x0.996 | - | x0.993 | x1.001 | x0.932 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.0339 | 0.0341 | x1.006 | level | 1 of 4 | x1.007 | - | x1.006 | x1.000 | x1.014 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.0339 | 0.0341 | x1.006 | level | 0 of 4 | x1.007 | - | x1.006 | x1.001 | x1.020 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.137 | 0.137 | x1.000 | level | 2 of 4 | x1.001 | - | x1.001 | x1.001 | x1.006 |
| blake3-servil-mt / solo / Collection / git objects | 0.00827 | 0.00830 | x1.003 | level | 2 of 4 | x1.001 | - | x0.996 | x0.995 | x0.982 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0128 | 0.0121 | x0.946 | level | 3 of 4 | x1.018 | - | x0.935 | x0.926 | x0.951 |
| blake3-servil-mt / solo / LentBatches / 16 | 7.579 | 7.534 | x0.994 | level | 4 of 4 | x0.994 | - | x0.994 | x1.002 | x0.886 |
| blake3-servil-mt / solo / LentBatches / 64 | 6.659 | 6.653 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.001 | x1.481 |
| blake3-servil-mt / solo / LentBatches / 256 | 6.630 | 6.619 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x0.876 |
| blake3-servil-mt / solo / LentBatches / 1024 | 7.037 | 7.032 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x6.554 |
| blake3-servil-mt / solo / LentBatches / 4096 | 6.814 | 6.802 | x0.998 | level | 2 of 4 | x0.998 | - | x0.997 | x1.000 | x0.393 |
| blake3-servil-mt / solo / LentBatches / 16384 | 3.230 | 3.221 | x0.997 | level | 3 of 4 | x1.004 | - | x0.995 | x0.996 | x0.990 |
| blake3-servil-mt / solo / LentBatches / 65536 | 3.009 | 2.821 | x0.938 | level | 4 of 4 | x0.855 | - | x0.942 | x1.007 | x0.950 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.0391 | 0.0403 | x1.031 | level | 1 of 4 | x1.016 | - | x1.033 | x1.000 | x1.014 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.0419 | 0.0385 | x0.919 | level | 4 of 4 | x1.044 | - | x0.918 | x1.000 | x1.062 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.124 | 0.124 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x0.901 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.0698 | 0.0711 | x1.019 | level | 0 of 4 | x1.012 | - | x1.021 | x1.009 | x1.004 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.0744 | 0.0650 | x0.873 | level | 3 of 4 | x0.735 | - | x0.872 | x1.023 | x0.924 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.0746 | 0.0788 | x1.057 | level | 1 of 4 | x1.132 | - | x1.057 | x0.967 | x1.091 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.0502 | 0.0497 | x0.989 | level | 4 of 4 | x0.971 | - | x0.990 | x1.007 | x0.969 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.0916 | 0.0984 | x1.074 | level | 2 of 4 | x1.285 | - | x1.072 | x0.957 | x0.927 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.0608 | 0.0613 | x1.009 | level | 1 of 4 | x0.993 | - | x1.011 | x1.023 | x1.004 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.130 | 0.131 | x1.008 | level | 1 of 4 | x0.992 | - | x1.006 | x1.022 | x1.005 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.0696 | 0.0706 | x1.014 | level | 2 of 4 | x1.087 | - | x1.014 | x0.996 | x0.856 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.0524 | 0.0538 | x1.027 | level | 2 of 4 | x1.007 | - | x1.029 | x1.032 | x1.064 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 0.294 | 0.292 | x0.994 | level | 2 of 4 | - | - | x0.981 | x0.993 | x0.981 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.161 | 0.163 | x1.011 | level | 2 of 4 | - | - | x1.009 | x1.002 | x0.988 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.187 | 0.183 | x0.979 | level | 3 of 4 | - | - | x0.987 | x0.982 | x1.010 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.156 | 0.156 | x1.005 | level | 2 of 4 | - | - | x1.005 | x1.000 | x0.987 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.214 | 0.213 | x0.994 | level | 4 of 4 | - | - | x0.984 | x1.000 | x0.995 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.152 | 0.154 | x1.011 | level | 2 of 4 | - | - | x1.009 | x1.001 | x1.034 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.0345 | 0.0342 | x0.992 | level | 2 of 4 | x1.028 | - | x0.992 | x1.006 | x1.005 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.0921 | 0.0921 | x1.000 | level | 2 of 4 | x0.989 | - | x1.001 | x1.000 | x0.997 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 3 of 4 | x1.003 | - | x1.002 | x1.000 | x0.974 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 6.475 | 6.799 | x1.050 | level | 1 of 4 | - | - | x1.028 | x0.997 | x1.054 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 1.807 | 1.822 | x1.009 | level | 2 of 4 | - | - | x1.011 | x0.997 | x1.056 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 0.620 | 0.640 | x1.033 | level | 2 of 4 | - | - | x1.027 | x0.998 | x1.009 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 0.948 | 0.948 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.444 |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 1.247 | 1.251 | x1.003 | level | 2 of 4 | x1.004 | - | x1.000 | x0.999 | x1.333 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.365 | 0.365 | x1.001 | level | 1 of 4 | x1.001 | - | x1.000 | x1.000 | x1.486 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 5.051 | 5.500 | x1.089 | level | 1 of 4 | x1.061 | - | x1.090 | x0.999 | x1.013 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.0860 | 0.0809 | x0.941 | level | 2 of 4 | x0.912 | - | x0.941 | x1.001 | x1.022 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0297 | 0.0298 | x1.003 | level | 1 of 4 | x0.981 | - | x1.003 | x1.000 | x0.999 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 0.352 | 0.353 | x1.003 | level | 3 of 4 | x0.904 | - | x1.002 | x1.000 | x0.988 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0361 | 0.0364 | x1.009 | level | 1 of 4 | x0.989 | - | x1.009 | x1.005 | x0.974 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00344 | 0.00347 | x1.010 | level | 1 of 4 | x1.003 | - | x1.013 | x1.011 | x0.922 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 0.418 | 0.425 | x1.017 | level | 2 of 4 | - | - | x1.017 | x1.000 | x0.999 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.218 | 0.217 | x0.994 | level | 2 of 4 | - | - | x0.991 | x1.000 | x0.985 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.117 | 0.116 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.984 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.0818 | 0.0781 | x0.955 | level | 3 of 4 | - | - | x0.953 | x1.000 | x0.992 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.0627 | 0.0634 | x1.012 | level | 2 of 4 | - | - | x1.012 | x1.000 | x0.963 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.111 | 0.0972 | x0.874 | level | 4 of 4 | - | - | x0.998 | x0.997 | x1.012 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.0474 | 0.0466 | x0.981 | level | 2 of 4 | - | - | x1.005 | x1.010 | x0.990 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0399 | 0.0396 | x0.993 | level | 3 of 4 | - | - | x0.990 | x1.000 | x0.973 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0383 | 0.0379 | x0.989 | level | 3 of 4 | - | - | x0.989 | x1.000 | x0.974 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0391 | 0.0388 | x0.993 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.997 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.0407 | 0.0397 | x0.977 | level | 4 of 4 | - | - | x0.977 | x1.000 | x1.000 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.0501 | 0.0460 | x0.918 | level | 4 of 4 | - | - | x0.918 | x1.000 | x1.051 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.0538 | 0.0493 | x0.916 | level | 4 of 4 | - | - | x0.906 | x1.000 | x1.102 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 4.443 | 4.398 | x0.990 | level | 2 of 4 | - | - | x0.984 | x1.000 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 3.146 | 3.048 | x0.969 | level | 3 of 4 | - | - | x0.962 | x1.000 | x1.037 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 3.136 | 3.153 | x1.005 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.054 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 2.826 | 2.890 | x1.023 | level | 0 of 4 | - | - | x1.022 | x1.000 | x0.961 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 3.661 | 3.587 | x0.980 | level | 2 of 4 | - | - | x0.996 | x0.977 | x0.989 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 3.137 | 2.906 | x0.926 | level | 3 of 4 | - | - | x0.911 | x0.987 | x0.977 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 3.186 | 3.194 | x1.002 | level | 2 of 4 | - | - | x1.005 | x0.973 | x0.916 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 0.940 | 0.939 | x0.999 | level | 3 of 4 | - | - | x0.998 | x0.990 | x1.251 |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 1.079 | 1.079 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.994 | x1.128 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 1.153 | 1.153 | x1.000 | level | 3 of 4 | - | - | x1.000 | x0.997 | x1.072 |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 1.189 | 1.189 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.998 | x1.115 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 1.212 | 1.212 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.999 | x0.833 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.358 | 0.358 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.870 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.114 | 0.114 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.947 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.0810 | 0.0811 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.000 | x0.843 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.0759 | 0.0759 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.804 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.0548 | 0.0543 | x0.991 | level | 3 of 4 | - | - | x0.989 | x1.000 | x1.010 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.0451 | 0.0449 | x0.996 | level | 3 of 4 | - | - | x0.992 | x1.000 | x0.900 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.0565 | 0.0547 | x0.968 | level | 4 of 4 | - | - | x0.973 | x0.924 | x1.077 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.0505 | 0.0511 | x1.012 | level | 2 of 4 | - | - | x1.014 | x1.019 | x0.993 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.136 | 0.136 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.994 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0160 | 0.0159 | x0.995 | level | 2 of 4 | - | - | x1.096 | x1.101 | x1.112 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0183 | 0.0179 | x0.979 | level | 3 of 4 | - | - | x1.137 | x1.080 | x1.076 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 7.599 | 7.562 | x0.995 | level | 4 of 4 | - | - | x0.995 | x1.002 | x0.803 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 6.648 | 6.668 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.001 | x1.205 |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 6.578 | 6.590 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.022 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 7.042 | 7.046 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.792 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 6.804 | 6.802 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.023 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 3.713 | 3.788 | x1.020 | level | 1 of 4 | - | - | x1.024 | x1.016 | x1.029 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 3.118 | 3.371 | x1.081 | level | 1 of 4 | - | - | x1.077 | x1.015 | x1.035 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.0593 | 0.0597 | x1.007 | level | 1 of 4 | - | - | x1.001 | x0.998 | x0.984 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.0580 | 0.0582 | x1.003 | level | 2 of 4 | - | - | x0.994 | x0.999 | x0.984 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.124 | 0.124 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.000 | x0.586 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.0778 | 0.0780 | x1.003 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.004 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.104 | 0.0911 | x0.874 | level | 4 of 4 | - | - | x0.872 | x1.029 | x0.893 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.123 | 0.124 | x1.009 | level | 1 of 4 | - | - | x1.014 | x1.006 | x1.018 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.0691 | 0.0698 | x1.010 | level | 1 of 4 | - | - | x1.006 | x1.016 | x1.042 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.169 | 0.181 | x1.067 | level | 2 of 4 | - | - | x1.068 | x0.913 | x1.110 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.0819 | 0.0816 | x0.996 | level | 2 of 4 | - | - | x0.993 | x0.987 | x1.031 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.185 | 0.181 | x0.974 | level | 2 of 4 | - | - | x0.978 | x0.960 | x1.045 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.108 | 0.102 | x0.946 | level | 3 of 4 | - | - | x0.940 | x1.043 | x0.813 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.0680 | 0.0680 | x1.000 | level | 2 of 4 | - | - | x1.001 | x0.993 | x1.019 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.0487 | 0.0462 | x0.949 | level | 3 of 4 | - | - | x0.944 | x1.004 | x0.992 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.0921 | 0.0921 | x1.000 | level | 1 of 4 | - | - | x0.971 | x1.001 | x0.970 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 1 of 4 | - | - | x0.994 | x1.001 | x1.024 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 0.947 | 0.947 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.081 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 1.246 | 1.246 | x1.000 | level | 3 of 4 | - | - | x1.000 | x0.999 | x0.889 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.364 | 0.365 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.000 | x1.157 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 16.674 | 18.186 | x1.091 | level | 1 of 4 | - | - | x1.050 | x1.001 | x1.003 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.319 | 0.327 | x1.025 | level | 2 of 4 | - | - | x1.070 | x1.007 | x1.029 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0400 | 0.0397 | x0.993 | level | 3 of 4 | - | - | x0.989 | x1.004 | x1.005 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 0.360 | 0.359 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.018 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0769 | 0.0766 | x0.997 | level | 2 of 4 | - | - | x0.994 | x1.002 | x0.988 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.00635 | 0.00655 | x1.032 | level | 1 of 4 | - | - | x1.155 | x1.191 | x1.160 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 B | 0.603 | 0.612 | x1.016 | level | 2 of 4 | - | - | x1.016 | x1.000 | x0.990 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 128 B | 0.325 | 0.327 | x1.004 | level | 3 of 4 | - | - | x1.004 | x1.000 | x0.944 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 B | 0.202 | 0.204 | x1.011 | level | 2 of 4 | - | - | x1.010 | x1.000 | x0.988 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 512 B | 0.131 | 0.124 | x0.944 | level | 3 of 4 | - | - | x0.944 | x1.000 | x0.982 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 KiB | 0.0918 | 0.0937 | x1.020 | level | 2 of 4 | - | - | x1.020 | x1.000 | x0.989 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 KiB | 0.0835 | 0.0806 | x0.965 | level | 2 of 4 | - | - | x0.978 | x0.994 | x0.997 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 KiB | 0.0711 | 0.0692 | x0.974 | level | 3 of 4 | - | - | x0.970 | x0.999 | x1.005 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 KiB | 0.0615 | 0.0603 | x0.980 | level | 3 of 4 | - | - | x0.979 | x1.000 | x1.000 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 KiB | 0.0624 | 0.0603 | x0.966 | level | 4 of 4 | - | - | x0.966 | x1.000 | x0.996 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 MiB | 0.0566 | 0.0556 | x0.983 | level | 2 of 4 | - | - | x0.983 | x1.000 | x1.002 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 MiB | 0.0551 | 0.0540 | x0.980 | level | 2 of 4 | - | - | x0.980 | x0.999 | x1.004 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 MiB | 0.0566 | 0.0533 | x0.941 | level | 4 of 4 | - | - | x0.941 | x0.999 | x1.015 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 MiB | 0.0644 | 0.0605 | x0.940 | level | 3 of 4 | - | - | x0.939 | x1.000 | x1.017 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16 | 8.203 | 8.224 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.012 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 64 | 6.038 | 5.943 | x0.984 | level | 2 of 4 | - | - | x0.984 | x1.000 | x1.011 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 256 | 5.846 | 5.720 | x0.978 | level | 3 of 4 | - | - | x0.979 | x1.000 | x1.045 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 1024 | 4.666 | 4.652 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x1.024 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 4096 | 5.535 | 5.388 | x0.973 | level | 2 of 4 | - | - | x0.973 | x0.999 | x1.022 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16384 | 4.356 | 4.313 | x0.990 | level | 3 of 4 | - | - | x0.990 | x0.993 | x1.011 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 65536 | 3.344 | 3.166 | x0.947 | level | 3 of 4 | - | - | x0.948 | x1.001 | x0.959 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 B | 0.940 | 0.938 | x0.998 | level | 4 of 4 | - | - | x0.999 | x0.990 | x1.129 |
| blake3-servil-mt / shared-two-caches / LentMessages / 128 B | 1.079 | 1.079 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.994 | x1.197 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 B | 1.153 | 1.153 | x1.000 | level | 3 of 4 | - | - | x1.000 | x0.997 | x1.025 |
| blake3-servil-mt / shared-two-caches / LentMessages / 512 B | 1.189 | 1.189 | x1.000 | level | 0 of 4 | - | - | x1.000 | x0.998 | x1.160 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 KiB | 1.212 | 1.212 | x1.000 | level | 1 of 4 | - | - | x1.000 | x0.999 | x1.219 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 KiB | 0.357 | 0.358 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.987 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 KiB | 0.114 | 0.114 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.057 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 KiB | 0.0809 | 0.0809 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.064 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 KiB | 0.0770 | 0.0770 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.795 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 MiB | 0.0634 | 0.0641 | x1.011 | level | 2 of 4 | - | - | x1.014 | x1.019 | x1.003 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 MiB | 0.0445 | 0.0419 | x0.942 | level | 4 of 4 | - | - | x0.943 | x1.017 | x0.992 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 MiB | 0.0397 | 0.0354 | x0.893 | level | 3 of 4 | - | - | x0.892 | x1.026 | x0.905 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 MiB | 0.0376 | 0.0376 | x1.001 | level | 2 of 4 | - | - | x1.000 | x0.998 | x1.002 |
| blake3-servil-mt / shared-two-caches / Interleaved / 256 | 0.136 | 0.136 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.994 |
| blake3-servil-mt / shared-two-caches / Collection / git objects | 0.0153 | 0.0154 | x1.006 | level | 2 of 4 | - | - | x1.006 | x1.002 | x0.992 |
| blake3-servil-mt / shared-two-caches / Collection / Nix files | 0.0177 | 0.0173 | x0.975 | level | 3 of 4 | - | - | x0.976 | x0.976 | x1.007 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16 | 7.588 | 7.552 | x0.995 | level | 4 of 4 | - | - | x0.995 | x1.002 | x1.067 |
| blake3-servil-mt / shared-two-caches / LentBatches / 64 | 6.643 | 6.648 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.918 |
| blake3-servil-mt / shared-two-caches / LentBatches / 256 | 6.568 | 6.584 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.848 |
| blake3-servil-mt / shared-two-caches / LentBatches / 1024 | 7.030 | 7.039 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.842 |
| blake3-servil-mt / shared-two-caches / LentBatches / 4096 | 6.931 | 7.101 | x1.025 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.039 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16384 | 4.311 | 4.261 | x0.988 | level | 3 of 4 | - | - | x0.989 | x1.007 | x1.015 |
| blake3-servil-mt / shared-two-caches / LentBatches / 65536 | 2.984 | 3.084 | x1.034 | level | 1 of 4 | - | - | x1.036 | x1.005 | x1.023 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / git objects | 0.0636 | 0.0636 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.998 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / Nix files | 0.0633 | 0.0611 | x0.965 | level | 3 of 4 | - | - | x0.965 | x1.000 | x1.010 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1024 | 0.126 | 0.126 | x0.995 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.586 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 4096 | 0.0747 | 0.0747 | x1.000 | level | 2 of 4 | - | - | x1.006 | x1.007 | x0.993 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 16384 | 0.0855 | 0.0832 | x0.974 | level | 3 of 4 | - | - | x0.975 | x1.011 | x0.973 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 | 0.0828 | 0.0846 | x1.021 | level | 2 of 4 | - | - | x1.022 | x0.995 | x1.032 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 262144 | 0.0614 | 0.0616 | x1.004 | level | 2 of 4 | - | - | x1.004 | x1.020 | x0.999 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 32 B | 0.175 | 0.176 | x1.003 | level | 2 of 4 | - | - | x1.001 | x0.982 | x1.016 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 32 B | 0.0796 | 0.0802 | x1.008 | level | 2 of 4 | - | - | x1.009 | x0.997 | x1.037 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 16 B | 0.158 | 0.158 | x0.999 | level | 3 of 4 | - | - | x1.003 | x0.969 | x0.991 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 48 B | 0.121 | 0.124 | x1.030 | level | 2 of 4 | - | - | x1.032 | x0.985 | x1.097 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 48 B | 0.0649 | 0.0645 | x0.994 | level | 3 of 4 | - | - | x0.994 | x0.996 | x0.998 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / saturated | 0.0629 | 0.0627 | x0.997 | level | 1 of 4 | - | - | x0.996 | x1.004 | x0.997 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 2 μs | 0.0922 | 0.0922 | x1.000 | level | 3 of 4 | - | - | x0.975 | x1.000 | x0.987 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 3 of 4 | - | - | x1.042 | x1.009 | x1.003 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 64 B | 0.946 | 0.946 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.052 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 1 KiB | 1.246 | 1.246 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.999 | x1.117 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 4 KiB | 0.364 | 0.365 | x1.001 | level | 0 of 4 | - | - | x1.002 | x1.000 | x1.004 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 64 B | 17.110 | 16.760 | x0.980 | level | 3 of 4 | - | - | x1.011 | x1.007 | x0.985 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 4 KiB | 0.283 | 0.289 | x1.021 | level | 1 of 4 | - | - | x1.035 | x0.994 | x1.020 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 1 MiB | 0.0580 | 0.0554 | x0.955 | level | 3 of 4 | - | - | x0.955 | x1.000 | x1.000 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 64 B | 0.426 | 0.426 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.953 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 4 KiB | 0.0633 | 0.0607 | x0.959 | level | 4 of 4 | - | - | x0.987 | x0.978 | x0.988 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 1 MiB | 0.00736 | 0.00741 | x1.008 | level | 2 of 4 | - | - | x1.073 | x1.108 | x1.158 |
