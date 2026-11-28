# Nightly drift check: 45a23f074c04 -> e7645eb3f985

- Host: bench-9700x
- Experiment: `bench=523e5c96126cf9cc2767e50095bf9e2abbf27abf|base=45a23f074c045ba970b00cd1a96d568fee8f7138|target=e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b|cells=all|layouts=default`
- bench-hashes: `523e5c96126cf9cc2767e50095bf9e2abbf27abf`
- BLAKE3-Servil base: `45a23f074c045ba970b00cd1a96d568fee8f7138`
- BLAKE3-Servil target: `e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b`
- Scope: `--cells all` (layouts: default)
- Deciding stage: stage 2 (kept-drift/second)
- Verdict: **no regression** (exit `0`)

## Stage 2 (deciding, kept-drift/second)

compare: old side: bench 523e5c96126c clean; servil 45a23f074c04 clean
compare: new side: bench 523e5c96126c clean; servil e7645eb3f985 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / ManyMessages / 1 | 647.928 | 553.078 | x0.854 | faster | 52 of 64 | - | - | x0.887 | x0.942 | x0.853 |
| blake3-servil-st / solo / ManyMessages / 3 | 241.519 | 237.214 | x0.982 | level | 37 of 64 | - | - | x0.992 | x1.001 | x1.011 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 237.189 | 231.742 | x0.977 | level | 52 of 64 | - | - | x0.987 | x0.947 | x0.772 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 160.438 | 156.816 | x0.977 | level | 62 of 64 | - | - | x0.987 | x0.947 | - |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.725 | 0.725 | x1.000 | level | 39 of 64 | x1.000 | - | x1.000 | x0.988 | x1.188 |
| blake3-servil-mt / solo / ManyMessages / 2 | 313.985 | 301.117 | x0.959 | level | 37 of 64 | - | - | x0.977 | x1.002 | x0.997 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0269 | 0.0269 | x1.000 | level | 30 of 64 | x1.000 | - | x1.000 | x1.000 | x1.001 |
| blake3-servil-mt / solo / LentBatches / 16384 | 2.647 | 2.666 | x1.007 | level | 30 of 64 | x1.005 | - | x1.000 | x1.000 | x1.005 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0321 | 0.0322 | x1.002 | level | 35 of 64 | - | - | x1.006 | x1.000 | x1.002 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 3.036 | 3.045 | x1.003 | level | 32 of 64 | - | - | x0.999 | x0.997 | x0.996 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 523e5c96126c clean; servil 45a23f074c04 clean
compare: new side: bench 523e5c96126c clean; servil e7645eb3f985 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 6.105 | 5.486 | x0.899 | level | 3 of 4 | - | - | x0.937 | x0.995 | x1.027 |
| blake3-servil-st / solo / OneMessage / 128 B | 3.867 | 3.632 | x0.939 | level | 3 of 4 | - | - | x0.963 | x0.992 | x1.036 |
| blake3-servil-st / solo / OneMessage / 256 B | 2.499 | 2.361 | x0.945 | level | 2 of 4 | - | - | x0.974 | x0.994 | x0.995 |
| blake3-servil-st / solo / OneMessage / 512 B | 1.782 | 1.729 | x0.971 | level | 2 of 4 | - | - | x0.986 | x1.002 | x1.025 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 1.474 | 1.444 | x0.979 | level | 2 of 4 | - | - | x0.985 | x1.000 | x1.052 |
| blake3-servil-st / solo / OneMessage / 1536 B | 1.335 | 1.374 | x1.030 | level | 1 of 4 | - | - | x1.027 | x1.000 | x1.023 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 0.858 | 0.828 | x0.965 | level | 4 of 4 | - | - | x0.957 | x1.001 | x1.001 |
| blake3-servil-st / solo / OneMessage / 2304 B | 1.014 | 1.013 | x0.999 | level | 3 of 4 | - | - | x1.001 | x1.001 | x1.012 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 0.720 | 0.718 | x0.998 | level | 2 of 4 | - | - | x0.986 | x1.000 | x1.033 |
| blake3-servil-st / solo / OneMessage / 3839 B | 0.784 | 0.747 | x0.953 | level | 4 of 4 | - | - | x0.957 | x1.000 | x1.019 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 0.456 | 0.444 | x0.973 | level | 3 of 4 | - | - | x0.979 | x1.002 | x1.022 |
| blake3-servil-st / solo / OneMessage / 4470 B | 0.577 | 0.582 | x1.009 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.028 |
| blake3-servil-st / solo / OneMessage / 7935 B | 0.608 | 0.605 | x0.996 | level | 3 of 4 | - | - | x0.969 | x1.000 | x1.028 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 0.353 | 0.340 | x0.965 | level | 3 of 4 | - | - | x0.973 | x1.000 | x1.026 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 0.219 | 0.213 | x0.975 | level | 2 of 4 | - | - | x0.979 | x1.001 | x0.988 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 0.181 | 0.189 | x1.049 | level | 1 of 4 | - | - | x1.043 | x1.000 | x1.012 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 0.136 | 0.139 | x1.022 | level | 2 of 4 | - | - | x1.027 | x1.000 | x1.014 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.113 | 0.116 | x1.024 | level | 1 of 4 | - | - | x1.024 | x1.000 | x1.015 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.101 | 0.102 | x1.013 | level | 1 of 4 | - | - | x1.013 | x1.000 | x0.875 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.0907 | 0.0911 | x1.004 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.151 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.0853 | 0.0858 | x1.006 | level | 2 of 4 | - | - | x1.004 | x1.000 | x0.995 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.0852 | 0.0853 | x1.001 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.007 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.0854 | 0.0854 | x1.000 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.963 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.0849 | 0.0852 | x1.003 | level | 0 of 4 | - | - | x1.002 | x1.000 | x0.978 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.0907 | 0.0909 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.013 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.131 | 0.130 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.998 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.131 | 0.131 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.009 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.131 | 0.131 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.006 |
| blake3-servil-st / solo / ManyMessages / 1 | 674.953 | 556.619 | x0.825 | level | 4 of 4 | - | - | x0.844 | x0.932 | x0.822 |
| blake3-servil-st / solo / ManyMessages / 2 | 266.866 | 289.222 | x1.084 | level | 1 of 4 | - | - | x1.047 | x1.005 | x0.984 |
| blake3-servil-st / solo / ManyMessages / 3 | 201.805 | 221.960 | x1.100 | level | 0 of 4 | - | - | x1.055 | x1.004 | x0.965 |
| blake3-servil-st / solo / ManyMessages / 4 | 135.458 | 136.260 | x1.006 | level | 2 of 4 | - | - | x0.994 | x0.991 | x0.974 |
| blake3-servil-st / solo / ManyMessages / 6 | 102.076 | 112.844 | x1.105 | level | 1 of 4 | - | - | x1.074 | x0.989 | x0.978 |
| blake3-servil-st / solo / ManyMessages / 8 | 100.862 | 107.648 | x1.067 | level | 0 of 4 | - | - | x1.035 | x0.995 | x0.990 |
| blake3-servil-st / solo / ManyMessages / 12 | 77.833 | 81.089 | x1.042 | level | 0 of 4 | - | - | x1.020 | x0.985 | x0.997 |
| blake3-servil-st / solo / ManyMessages / 16 | 58.673 | 57.404 | x0.978 | level | 3 of 4 | - | - | x0.971 | x0.990 | x0.991 |
| blake3-servil-st / solo / ManyMessages / 24 | 50.862 | 50.145 | x0.986 | level | 2 of 4 | - | - | x0.983 | x0.999 | x0.990 |
| blake3-servil-st / solo / ManyMessages / 32 | 31.770 | 31.190 | x0.982 | level | 2 of 4 | - | - | x0.966 | x0.996 | x0.983 |
| blake3-servil-st / solo / ManyMessages / 48 | 23.712 | 23.108 | x0.975 | level | 3 of 4 | - | - | x0.973 | x0.998 | x0.991 |
| blake3-servil-st / solo / ManyMessages / 64 | 19.329 | 19.066 | x0.986 | level | 2 of 4 | - | - | x0.982 | x0.998 | x0.997 |
| blake3-servil-st / solo / ManyMessages / 128 | 13.837 | 13.190 | x0.953 | level | 4 of 4 | - | - | x0.941 | x0.999 | x0.986 |
| blake3-servil-st / solo / ManyMessages / 256 | 10.705 | 10.484 | x0.979 | level | 3 of 4 | - | - | x0.968 | x1.000 | x0.965 |
| blake3-servil-st / solo / ManyMessages / 512 | 9.286 | 8.956 | x0.964 | level | 3 of 4 | - | - | x0.963 | x1.000 | x0.937 |
| blake3-servil-st / solo / ManyMessages / 1024 | 8.146 | 8.180 | x1.004 | level | 1 of 4 | - | - | x0.996 | x1.000 | x1.003 |
| blake3-servil-st / solo / ManyMessages / 2048 | 7.783 | 7.726 | x0.993 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.032 |
| blake3-servil-st / solo / ManyMessages / 4096 | 7.532 | 7.637 | x1.014 | level | 1 of 4 | - | - | x1.014 | x1.000 | x1.066 |
| blake3-servil-st / solo / ManyMessages / 8192 | 7.063 | 7.139 | x1.011 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.118 |
| blake3-servil-st / solo / ManyMessages / 16384 | 6.809 | 6.817 | x1.001 | level | 3 of 4 | - | - | x1.005 | x1.000 | x1.025 |
| blake3-servil-st / solo / ManyMessages / 32768 | 6.803 | 6.861 | x1.008 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.024 |
| blake3-servil-st / solo / ManyMessages / 65536 | 6.944 | 6.992 | x1.007 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.047 |
| blake3-servil-st / solo / ManyMessages / 131072 | 7.258 | 7.298 | x1.005 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.024 |
| blake3-servil-st / solo / ManyMessages / 262144 | 7.784 | 7.824 | x1.005 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.025 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 1702.875 | 1697.267 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.989 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 641.328 | 627.508 | x0.978 | level | 4 of 4 | - | - | x0.978 | x1.000 | x0.986 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 493.471 | 493.099 | x0.999 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.927 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 443.261 | 446.451 | x1.007 | level | 0 of 4 | - | - | x1.008 | x1.000 | x1.095 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 3.471 | 3.494 | x1.007 | level | 1 of 4 | - | - | x0.995 | x0.996 | x1.035 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 2.422 | 2.422 | x1.000 | level | 2 of 4 | - | - | x0.999 | x0.997 | x1.192 |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 1.960 | 1.958 | x0.999 | level | 2 of 4 | - | - | x0.997 | x0.998 | x1.102 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 1.679 | 1.681 | x1.002 | level | 3 of 4 | - | - | x0.998 | x0.999 | x0.969 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 1.571 | 1.496 | x0.952 | level | 4 of 4 | - | - | x0.999 | x0.999 | x0.938 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 1.141 | 1.173 | x1.028 | level | 0 of 4 | - | - | x0.998 | x1.000 | x1.342 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 0.828 | 0.819 | x0.989 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.703 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 0.908 | 0.919 | x1.012 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.823 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 0.591 | 0.600 | x1.016 | level | 1 of 4 | - | - | x0.999 | x1.000 | x2.346 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 0.488 | 0.476 | x0.976 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.577 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 0.437 | 0.441 | x1.009 | level | 0 of 4 | - | - | x1.001 | x1.000 | x2.402 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 0.545 | 0.540 | x0.991 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.425 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 0.277 | 0.271 | x0.979 | level | 4 of 4 | - | - | x1.002 | x1.000 | x0.804 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 0.258 | 0.253 | x0.980 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.743 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 0.144 | 0.144 | x0.996 | level | 2 of 4 | - | - | x0.997 | x1.000 | x2.463 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 0.101 | 0.0978 | x0.970 | level | 4 of 4 | - | - | x1.001 | x1.000 | x1.250 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.0921 | 0.0900 | x0.977 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.062 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.0885 | 0.0855 | x0.966 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.683 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.0880 | 0.0859 | x0.976 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.806 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.0947 | 0.0949 | x1.002 | level | 1 of 4 | - | - | x0.997 | x1.000 | x1.037 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.0976 | 0.0980 | x1.003 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.042 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.0989 | 0.0992 | x1.004 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.035 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.0979 | 0.0978 | x0.999 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.007 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.0962 | 0.0969 | x1.007 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.979 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.0947 | 0.0961 | x1.014 | level | 1 of 4 | - | - | x0.996 | x1.000 | x1.002 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.126 | 0.124 | x0.990 | level | 4 of 4 | - | - | x0.990 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.130 | 0.129 | x0.999 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.008 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.130 | 0.130 | x1.002 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.006 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 239.804 | 233.666 | x0.974 | level | 4 of 4 | - | - | x0.985 | x0.945 | x1.198 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 119.574 | 118.368 | x0.990 | level | 3 of 4 | - | - | x0.997 | x1.002 | x2.044 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 104.068 | 102.657 | x0.986 | level | 3 of 4 | - | - | x0.992 | x1.002 | x1.417 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 61.565 | 60.298 | x0.979 | level | 3 of 4 | - | - | x0.991 | x1.002 | x0.901 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 53.222 | 52.896 | x0.994 | level | 3 of 4 | - | - | x0.993 | x1.002 | x0.565 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 34.337 | 32.634 | x0.950 | level | 4 of 4 | - | - | x0.975 | x1.002 | x1.657 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 30.292 | 29.812 | x0.984 | level | 2 of 4 | - | - | x0.980 | x1.001 | x1.319 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 18.126 | 17.039 | x0.940 | level | 4 of 4 | - | - | x0.965 | x1.001 | x1.735 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 16.885 | 15.768 | x0.934 | level | 3 of 4 | - | - | x0.960 | x1.001 | x1.975 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 12.852 | 12.238 | x0.952 | level | 3 of 4 | - | - | x0.966 | x1.001 | x0.578 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 10.958 | 10.691 | x0.976 | level | 3 of 4 | - | - | x0.979 | x1.001 | x2.467 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 10.137 | 9.923 | x0.979 | level | 3 of 4 | - | - | x0.977 | x1.001 | x1.096 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 8.630 | 8.696 | x1.008 | level | 2 of 4 | - | - | x0.985 | x1.001 | x1.050 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 8.211 | 8.037 | x0.979 | level | 3 of 4 | - | - | x0.981 | x1.001 | x1.078 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 7.757 | 7.642 | x0.985 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.641 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 7.501 | 7.568 | x1.009 | level | 1 of 4 | - | - | x0.997 | x1.000 | x1.198 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 7.565 | 7.484 | x0.989 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.067 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 7.710 | 7.740 | x1.004 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.943 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 8.410 | 8.477 | x1.008 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.107 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 8.529 | 8.431 | x0.989 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.068 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 8.534 | 8.757 | x1.026 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.031 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 8.369 | 8.404 | x1.004 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.009 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 7.817 | 7.830 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.989 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 8.447 | 8.415 | x0.996 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.004 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 2.447 | 2.472 | x1.011 | level | 1 of 4 | - | - | x1.005 | x0.995 | x1.141 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 1.699 | 1.701 | x1.002 | level | 2 of 4 | - | - | x0.998 | x0.997 | x0.832 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.357 | 1.358 | x1.001 | level | 1 of 4 | - | - | x0.998 | x0.998 | x1.636 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.169 | 1.167 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.999 | x1.119 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.081 | 1.079 | x0.998 | level | 2 of 4 | - | - | x0.999 | x0.999 | x0.914 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 0.809 | 0.810 | x1.001 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.523 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.584 | 0.584 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.731 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.648 | 0.649 | x1.002 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.697 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.419 | 0.418 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.365 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.341 | 0.341 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.222 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.311 | 0.324 | x1.043 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.836 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.393 | 0.383 | x0.975 | level | 4 of 4 | - | - | x0.999 | x1.000 | x1.038 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.192 | 0.192 | x1.001 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.895 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.179 | 0.178 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.249 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.101 | 0.100 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.677 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.0706 | 0.0709 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.844 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.0678 | 0.0655 | x0.966 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.494 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.0627 | 0.0635 | x1.013 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.306 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.0622 | 0.0625 | x1.004 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.398 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.0675 | 0.0674 | x0.998 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.036 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.0703 | 0.0698 | x0.994 | level | 4 of 4 | - | - | x0.996 | x1.000 | x1.031 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.0703 | 0.0703 | x1.001 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.003 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.0699 | 0.0698 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.994 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.0698 | 0.0696 | x0.997 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.966 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.0713 | 0.0712 | x0.999 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.990 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.128 | 0.127 | x0.992 | level | 4 of 4 | - | - | x0.992 | x1.000 | x0.998 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.131 | 0.131 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.009 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.131 | 0.131 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 168.015 | 162.746 | x0.969 | level | 4 of 4 | - | - | x0.975 | x0.946 | x1.284 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 83.370 | 82.957 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.002 | x5.726 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 72.679 | 72.092 | x0.992 | level | 3 of 4 | - | - | x0.993 | x1.002 | x1.863 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 42.959 | 42.388 | x0.987 | level | 2 of 4 | - | - | x0.990 | x1.002 | x1.483 |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 36.976 | 36.769 | x0.994 | level | 3 of 4 | - | - | x0.995 | x1.002 | x2.959 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 23.780 | 22.561 | x0.949 | level | 4 of 4 | - | - | x0.967 | x1.001 | x0.794 |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 21.055 | 20.442 | x0.971 | level | 2 of 4 | - | - | x0.977 | x1.001 | x1.274 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 12.506 | 11.818 | x0.945 | level | 3 of 4 | - | - | x0.964 | x1.001 | x1.080 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 11.611 | 11.009 | x0.948 | level | 3 of 4 | - | - | x0.961 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 8.808 | 8.404 | x0.954 | level | 3 of 4 | - | - | x0.967 | x1.001 | x2.126 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 7.570 | 7.571 | x1.000 | level | 2 of 4 | - | - | x0.979 | x1.001 | x2.171 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 7.154 | 6.768 | x0.946 | level | 3 of 4 | - | - | x0.978 | x1.001 | x0.722 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 6.031 | 5.941 | x0.985 | level | 3 of 4 | - | - | x0.987 | x1.001 | x0.967 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 5.685 | 5.646 | x0.993 | level | 3 of 4 | - | - | x0.994 | x1.001 | x1.179 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 5.459 | 5.442 | x0.997 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.746 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 5.368 | 5.366 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.344 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 5.350 | 5.341 | x0.998 | level | 1 of 4 | - | - | x0.998 | x1.000 | x1.025 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 5.519 | 5.495 | x0.996 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.900 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 5.869 | 5.865 | x0.999 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.093 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 6.030 | 6.028 | x1.000 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.049 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 6.100 | 6.098 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.023 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 6.008 | 6.037 | x1.005 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.000 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 6.069 | 6.117 | x1.008 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.013 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 7.128 | 7.116 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.003 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.752 | 0.752 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x0.989 | x1.197 |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 0.860 | 0.858 | x0.998 | level | 4 of 4 | x0.998 | - | x0.998 | x0.994 | x2.137 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 0.917 | 0.916 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x0.997 | x0.984 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 0.945 | 0.945 | x1.000 | level | 3 of 4 | x1.000 | - | x0.999 | x0.998 | x1.218 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 0.963 | 0.963 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.999 | x2.114 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.285 | 0.285 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.618 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.0909 | 0.0911 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x1.228 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.0654 | 0.0652 | x0.997 | level | 4 of 4 | x0.997 | - | x0.997 | x1.000 | x1.366 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.0668 | 0.0668 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.773 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.0678 | 0.0676 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x0.936 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.0686 | 0.0688 | x1.003 | level | 1 of 4 | x1.003 | - | x1.002 | x1.000 | x0.990 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.0689 | 0.0689 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x0.960 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.0797 | 0.0797 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.994 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 6.059 | 6.102 | x1.007 | level | 2 of 4 | x1.007 | - | x1.007 | x1.002 | x1.097 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 5.377 | 5.358 | x0.996 | level | 2 of 4 | x0.996 | - | x0.997 | x1.001 | x1.103 |
| blake3-servil-st / solo / ContinuousBatches / 256 | 5.297 | 5.308 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.000 | x1.492 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 5.625 | 5.632 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x1.016 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 5.500 | 5.528 | x1.005 | level | 1 of 4 | x1.005 | - | x1.005 | x1.000 | x0.509 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 6.131 | 6.159 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.000 | x1.026 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 6.178 | 6.180 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.871 |
| blake3-servil-st / solo / LentMessages / 64 B | 0.752 | 0.752 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x0.989 | x1.197 |
| blake3-servil-st / solo / LentMessages / 128 B | 0.860 | 0.858 | x0.998 | level | 4 of 4 | x0.998 | - | x0.998 | x0.994 | x2.137 |
| blake3-servil-st / solo / LentMessages / 256 B | 0.917 | 0.916 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x0.997 | x0.984 |
| blake3-servil-st / solo / LentMessages / 512 B | 0.945 | 0.945 | x1.000 | level | 3 of 4 | x1.000 | - | x0.999 | x0.998 | x1.218 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 0.963 | 0.963 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.999 | x2.114 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.285 | 0.285 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.618 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.0909 | 0.0911 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x1.228 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.0654 | 0.0652 | x0.997 | level | 4 of 4 | x0.997 | - | x0.997 | x1.000 | x1.366 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.0615 | 0.0621 | x1.010 | level | 1 of 4 | x1.010 | - | x1.009 | x1.000 | x3.701 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.0688 | 0.0690 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x0.997 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.0701 | 0.0699 | x0.997 | level | 2 of 4 | x0.997 | - | x0.996 | x1.000 | x1.019 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.0756 | 0.0759 | x1.004 | level | 1 of 4 | x1.004 | - | x1.003 | x1.000 | x1.022 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.133 | 0.133 | x1.004 | level | 1 of 4 | x1.004 | - | x1.004 | x1.000 | x1.014 |
| blake3-servil-st / solo / Interleaved / 256 | 0.110 | 0.109 | x0.990 | level | 4 of 4 | x0.990 | - | x0.989 | x0.995 | x0.976 |
| blake3-servil-st / solo / Collection / git objects | 0.0848 | 0.0847 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x1.000 | x1.004 |
| blake3-servil-st / solo / Collection / Nix files | 0.0745 | 0.0744 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.007 |
| blake3-servil-st / solo / LentBatches / 16 | 6.059 | 6.102 | x1.007 | level | 2 of 4 | x1.007 | - | x1.007 | x1.002 | x1.097 |
| blake3-servil-st / solo / LentBatches / 64 | 5.377 | 5.358 | x0.996 | level | 2 of 4 | x0.996 | - | x0.997 | x1.001 | x1.103 |
| blake3-servil-st / solo / LentBatches / 256 | 5.297 | 5.308 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.000 | x1.492 |
| blake3-servil-st / solo / LentBatches / 1024 | 5.625 | 5.632 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x1.016 |
| blake3-servil-st / solo / LentBatches / 4096 | 5.500 | 5.528 | x1.005 | level | 1 of 4 | x1.005 | - | x1.005 | x1.000 | x0.509 |
| blake3-servil-st / solo / LentBatches / 16384 | 6.131 | 6.159 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.000 | x1.026 |
| blake3-servil-st / solo / LentBatches / 65536 | 6.178 | 6.180 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.871 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.110 | 0.110 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.001 | x0.954 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.118 | 0.118 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.001 | x0.963 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.0996 | 0.0996 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x3.294 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.107 | 0.107 | x0.998 | level | 3 of 4 | x0.998 | - | x0.999 | x1.000 | x0.923 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.108 | 0.107 | x0.985 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.020 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.120 | 0.120 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.983 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.160 | 0.160 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x1.000 | x1.000 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 0.308 | 0.308 | x1.002 | level | 1 of 4 | x1.002 | - | x1.001 | x1.000 | x0.914 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 0.389 | 0.389 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.005 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 0.700 | 0.702 | x1.003 | level | 2 of 4 | x1.003 | - | x1.003 | x1.000 | x1.038 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.216 | 0.216 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x0.869 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.286 | 0.286 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x1.001 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.242 | 0.242 | x1.002 | level | 1 of 4 | - | - | x1.001 | x1.004 | x1.019 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.208 | 0.205 | x0.984 | level | 4 of 4 | - | - | x0.986 | x1.000 | x1.022 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.266 | 0.261 | x0.982 | level | 3 of 4 | - | - | x1.024 | x1.008 | x0.997 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.231 | 0.232 | x1.004 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.028 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.194 | 0.197 | x1.017 | level | 1 of 4 | - | - | x1.019 | x1.019 | x1.031 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.169 | 0.168 | x1.000 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.041 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.0838 | 0.0837 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x0.969 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.0922 | 0.0922 | x1.000 | level | 1 of 4 | x0.999 | - | x0.998 | x1.000 | x0.976 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 3 of 4 | x0.998 | - | x0.998 | x1.000 | x1.049 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 7.602 | 7.407 | x0.974 | level | 2 of 4 | - | - | x0.972 | x1.010 | x1.002 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 1.852 | 1.796 | x0.969 | level | 3 of 4 | - | - | x0.979 | x1.001 | x0.986 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 0.553 | 0.545 | x0.985 | level | 3 of 4 | - | - | x0.988 | x1.001 | x1.010 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 0.807 | 0.807 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | x1.430 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 0.990 | 0.990 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.999 | x0.999 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.291 | 0.294 | x1.011 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x0.890 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.760 | 0.760 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.989 | x0.808 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.285 | 0.285 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.000 | x0.773 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.0679 | 0.0676 | x0.996 | level | 2 of 4 | x0.996 | - | x0.994 | x1.000 | x0.919 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.726 | 0.726 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x0.988 | x0.612 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.281 | 0.281 | x0.999 | level | 4 of 4 | x0.999 | - | x0.999 | x1.000 | x1.005 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.0567 | 0.0563 | x0.993 | level | 3 of 4 | x0.993 | - | x0.994 | x1.000 | x0.767 |
| blake3-servil-mt / solo / OneMessage / 64 B | 6.970 | 6.049 | x0.868 | level | 4 of 4 | - | - | x0.905 | x0.993 | x1.050 |
| blake3-servil-mt / solo / OneMessage / 128 B | 3.935 | 3.700 | x0.940 | level | 2 of 4 | - | - | x0.953 | x0.999 | x1.044 |
| blake3-servil-mt / solo / OneMessage / 256 B | 2.641 | 2.538 | x0.961 | level | 2 of 4 | - | - | x0.956 | x0.995 | x1.034 |
| blake3-servil-mt / solo / OneMessage / 512 B | 1.832 | 1.793 | x0.979 | level | 2 of 4 | - | - | x0.969 | x1.001 | x1.067 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 1.474 | 1.460 | x0.990 | level | 2 of 4 | - | - | x0.985 | x1.001 | x1.038 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 1.368 | 1.402 | x1.024 | level | 1 of 4 | - | - | x1.013 | x0.999 | x1.009 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 0.860 | 0.820 | x0.954 | level | 4 of 4 | - | - | x0.948 | x1.001 | x0.983 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 1.026 | 1.008 | x0.982 | level | 3 of 4 | - | - | x0.989 | x1.002 | x1.004 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 0.736 | 0.715 | x0.971 | level | 3 of 4 | - | - | x0.978 | x1.002 | x1.021 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 0.783 | 0.758 | x0.968 | level | 3 of 4 | - | - | x0.971 | x0.999 | x1.009 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 0.474 | 0.456 | x0.961 | level | 4 of 4 | - | - | x0.973 | x1.002 | x1.019 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 0.598 | 0.585 | x0.979 | level | 3 of 4 | - | - | x0.983 | x1.001 | x1.030 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 0.607 | 0.589 | x0.970 | level | 4 of 4 | - | - | x0.970 | x1.002 | x1.019 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 0.359 | 0.351 | x0.978 | level | 3 of 4 | - | - | x0.966 | x1.000 | x1.031 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 0.219 | 0.214 | x0.975 | level | 3 of 4 | - | - | x0.982 | x1.000 | x0.996 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 0.185 | 0.188 | x1.017 | level | 2 of 4 | - | - | x1.020 | x1.000 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 0.136 | 0.139 | x1.020 | level | 2 of 4 | - | - | x1.019 | x1.000 | x1.015 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.113 | 0.116 | x1.022 | level | 2 of 4 | - | - | x1.020 | x1.000 | x1.001 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.101 | 0.103 | x1.015 | level | 2 of 4 | - | - | x1.017 | x1.000 | x1.036 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.0594 | 0.0614 | x1.034 | level | 0 of 4 | - | - | x1.038 | x1.005 | x0.987 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.0488 | 0.0481 | x0.987 | level | 2 of 4 | - | - | x0.984 | x0.975 | x0.986 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.0431 | 0.0435 | x1.008 | level | 1 of 4 | - | - | x1.002 | x1.012 | x0.993 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.0415 | 0.0415 | x1.000 | level | 2 of 4 | - | - | x0.997 | x1.006 | x0.973 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.0395 | 0.0392 | x0.993 | level | 3 of 4 | - | - | x0.992 | x0.993 | x0.985 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.0386 | 0.0387 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.009 | x1.003 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.0743 | 0.0754 | x1.015 | level | 1 of 4 | - | - | x1.015 | x0.998 | x1.004 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.0742 | 0.0754 | x1.015 | level | 1 of 4 | - | - | x1.016 | x1.001 | x1.005 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.0741 | 0.0753 | x1.016 | level | 0 of 4 | - | - | x1.017 | x1.003 | x1.005 |
| blake3-servil-mt / solo / ManyMessages / 1 | 690.107 | 557.769 | x0.808 | level | 4 of 4 | - | - | x0.840 | x0.930 | x0.848 |
| blake3-servil-mt / solo / ManyMessages / 2 | 268.445 | 289.584 | x1.079 | level | 0 of 4 | - | - | x1.058 | x1.006 | x0.993 |
| blake3-servil-mt / solo / ManyMessages / 3 | 214.388 | 223.828 | x1.044 | level | 1 of 4 | - | - | x1.029 | x1.001 | x0.988 |
| blake3-servil-mt / solo / ManyMessages / 4 | 132.615 | 137.154 | x1.034 | level | 2 of 4 | - | - | x1.018 | x0.994 | x0.973 |
| blake3-servil-mt / solo / ManyMessages / 6 | 100.385 | 104.098 | x1.037 | level | 1 of 4 | - | - | x1.012 | x0.989 | x0.977 |
| blake3-servil-mt / solo / ManyMessages / 8 | 99.746 | 104.915 | x1.052 | level | 1 of 4 | - | - | x1.026 | x0.994 | x0.992 |
| blake3-servil-mt / solo / ManyMessages / 12 | 80.725 | 81.852 | x1.014 | level | 2 of 4 | - | - | x0.991 | x0.993 | x0.998 |
| blake3-servil-mt / solo / ManyMessages / 16 | 60.345 | 59.450 | x0.985 | level | 3 of 4 | - | - | x0.962 | x0.988 | x0.988 |
| blake3-servil-mt / solo / ManyMessages / 24 | 50.052 | 48.754 | x0.974 | level | 3 of 4 | - | - | x0.961 | x0.996 | x0.994 |
| blake3-servil-mt / solo / ManyMessages / 32 | 31.882 | 31.285 | x0.981 | level | 2 of 4 | - | - | x0.954 | x0.997 | x0.985 |
| blake3-servil-mt / solo / ManyMessages / 48 | 23.163 | 23.588 | x1.018 | level | 1 of 4 | - | - | x1.008 | x0.996 | x0.999 |
| blake3-servil-mt / solo / ManyMessages / 64 | 19.345 | 19.129 | x0.989 | level | 2 of 4 | - | - | x0.957 | x0.998 | x0.987 |
| blake3-servil-mt / solo / ManyMessages / 128 | 14.162 | 13.471 | x0.951 | level | 3 of 4 | - | - | x0.966 | x0.999 | x0.993 |
| blake3-servil-mt / solo / ManyMessages / 256 | 10.549 | 10.689 | x1.013 | level | 1 of 4 | - | - | x0.997 | x1.000 | x0.983 |
| blake3-servil-mt / solo / ManyMessages / 512 | 9.061 | 9.066 | x1.001 | level | 1 of 4 | - | - | x0.995 | x1.000 | x0.961 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 8.157 | 8.123 | x0.996 | level | 2 of 4 | - | - | x0.989 | x1.000 | x0.988 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 7.741 | 7.682 | x0.992 | level | 2 of 4 | - | - | x0.993 | x1.000 | x1.002 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 7.539 | 7.648 | x1.015 | level | 1 of 4 | - | - | x1.017 | x1.000 | x1.088 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 3.361 | 3.350 | x0.996 | level | 2 of 4 | - | - | x0.988 | x0.982 | x0.968 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 2.792 | 2.806 | x1.005 | level | 2 of 4 | - | - | x1.007 | x1.010 | x0.992 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 2.624 | 2.599 | x0.990 | level | 3 of 4 | - | - | x0.987 | x0.987 | x0.988 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 2.430 | 2.436 | x1.002 | level | 1 of 4 | - | - | x1.002 | x0.995 | x0.991 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 2.475 | 2.478 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.006 | x1.000 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 3.006 | 3.011 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.011 | x0.997 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 1699.834 | 1710.892 | x1.007 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.990 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 651.372 | 628.360 | x0.965 | level | 4 of 4 | - | - | x0.978 | x1.000 | x0.957 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 498.748 | 492.301 | x0.987 | level | 3 of 4 | - | - | x0.991 | x1.000 | x0.908 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 241.884 | 240.247 | x0.993 | level | 3 of 4 | - | - | x0.989 | x0.983 | x0.975 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 3.540 | 3.539 | x1.000 | level | 2 of 4 | - | - | x0.995 | x0.996 | x1.091 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 2.431 | 2.453 | x1.009 | level | 1 of 4 | - | - | x0.996 | x0.997 | x1.141 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 1.955 | 1.962 | x1.004 | level | 1 of 4 | - | - | x0.996 | x0.998 | x0.764 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 1.654 | 1.663 | x1.005 | level | 2 of 4 | - | - | x0.997 | x0.999 | x1.098 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 1.492 | 1.535 | x1.029 | level | 0 of 4 | - | - | x0.999 | x0.999 | x1.053 |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 1.155 | 1.158 | x1.003 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.686 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 0.827 | 0.819 | x0.989 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.962 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 0.924 | 0.896 | x0.970 | level | 4 of 4 | - | - | x0.998 | x1.000 | x0.509 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 0.585 | 0.593 | x1.014 | level | 1 of 4 | - | - | x0.998 | x1.000 | x1.072 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 0.481 | 0.485 | x1.009 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.390 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 0.439 | 0.436 | x0.992 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.611 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 0.540 | 0.548 | x1.014 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.850 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 0.272 | 0.277 | x1.018 | level | 0 of 4 | - | - | x1.000 | x1.000 | x0.883 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 0.260 | 0.255 | x0.983 | level | 3 of 4 | - | - | x0.990 | x1.000 | x0.917 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 0.141 | 0.145 | x1.023 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.849 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 0.0984 | 0.102 | x1.032 | level | 0 of 4 | - | - | x1.002 | x1.000 | x2.655 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.0913 | 0.0910 | x0.996 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.750 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.0875 | 0.0890 | x1.016 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.645 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.0873 | 0.0870 | x0.997 | level | 2 of 4 | - | - | x0.992 | x1.000 | x0.552 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.0596 | 0.0602 | x1.010 | level | 1 of 4 | - | - | x1.017 | x0.999 | x0.965 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.0517 | 0.0511 | x0.989 | level | 3 of 4 | - | - | x0.972 | x0.962 | x0.984 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.0469 | 0.0467 | x0.997 | level | 3 of 4 | - | - | x0.994 | x1.002 | x0.995 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.0445 | 0.0442 | x0.992 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.977 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.0420 | 0.0420 | x1.001 | level | 2 of 4 | - | - | x0.991 | x0.993 | x0.980 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.0388 | 0.0387 | x0.998 | level | 2 of 4 | - | - | x0.993 | x1.000 | x1.005 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.0694 | 0.0700 | x1.009 | level | 1 of 4 | - | - | x1.012 | x0.995 | x1.001 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.0733 | 0.0743 | x1.014 | level | 1 of 4 | - | - | x1.005 | x0.995 | x1.004 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.0738 | 0.0750 | x1.016 | level | 1 of 4 | - | - | x1.012 | x1.000 | x1.005 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 238.489 | 233.251 | x0.978 | level | 3 of 4 | - | - | x0.980 | x0.947 | x1.099 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 122.445 | 117.995 | x0.964 | level | 4 of 4 | - | - | x0.990 | x1.002 | x1.328 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 105.998 | 102.462 | x0.967 | level | 4 of 4 | - | - | x0.989 | x1.002 | x0.759 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 62.140 | 60.835 | x0.979 | level | 3 of 4 | - | - | x0.987 | x1.002 | x1.135 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 54.426 | 53.197 | x0.977 | level | 4 of 4 | - | - | x0.991 | x1.001 | x1.635 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 34.308 | 32.649 | x0.952 | level | 4 of 4 | - | - | x0.971 | x1.001 | x4.854 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 30.666 | 29.165 | x0.951 | level | 4 of 4 | - | - | x0.976 | x1.001 | x0.693 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 18.334 | 17.035 | x0.929 | level | 3 of 4 | - | - | x0.954 | x1.001 | x0.797 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 16.778 | 15.795 | x0.941 | level | 4 of 4 | - | - | x0.959 | x1.001 | x2.154 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 12.785 | 12.150 | x0.950 | level | 3 of 4 | - | - | x0.967 | x1.001 | x2.058 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 10.993 | 10.530 | x0.958 | level | 3 of 4 | - | - | x0.976 | x1.001 | x1.810 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 10.182 | 9.720 | x0.955 | level | 4 of 4 | - | - | x0.977 | x1.001 | x1.038 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 8.831 | 8.653 | x0.980 | level | 3 of 4 | - | - | x0.983 | x1.001 | x0.543 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 7.966 | 8.021 | x1.007 | level | 2 of 4 | - | - | x0.991 | x1.001 | x1.262 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 7.696 | 7.652 | x0.994 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.244 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 7.489 | 7.500 | x1.001 | level | 2 of 4 | - | - | x1.014 | x1.000 | x1.660 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 7.520 | 7.457 | x0.992 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.021 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 7.717 | 7.775 | x1.008 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.925 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 3.407 | 3.389 | x0.995 | level | 3 of 4 | - | - | x1.011 | x1.008 | x0.981 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 3.042 | 3.028 | x0.995 | level | 4 of 4 | - | - | x1.006 | x1.003 | x1.000 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 2.958 | 3.032 | x1.025 | level | 0 of 4 | - | - | x0.997 | x1.008 | x0.987 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 2.579 | 2.573 | x0.998 | level | 3 of 4 | - | - | x1.011 | x1.007 | x0.990 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 2.455 | 2.459 | x1.002 | level | 2 of 4 | - | - | x1.002 | x0.996 | x0.992 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 3.429 | 3.480 | x1.015 | level | 1 of 4 | - | - | x0.990 | x0.976 | x1.011 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 2.477 | 2.466 | x0.995 | level | 3 of 4 | - | - | x0.990 | x0.995 | x1.063 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 1.707 | 1.703 | x0.998 | level | 3 of 4 | - | - | x0.996 | x0.997 | x1.186 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.363 | 1.363 | x1.000 | level | 2 of 4 | - | - | x0.999 | x0.998 | x1.763 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.170 | 1.170 | x1.000 | level | 1 of 4 | - | - | x0.999 | x0.999 | x1.783 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.081 | 1.081 | x1.000 | level | 1 of 4 | - | - | x0.999 | x0.999 | x1.047 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 0.810 | 0.809 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.272 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.585 | 0.585 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.894 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 0.649 | 0.650 | x1.002 | level | 0 of 4 | - | - | x1.001 | x1.000 | x0.997 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.419 | 0.418 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.431 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.342 | 0.341 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.534 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.311 | 0.312 | x1.001 | level | 0 of 4 | - | - | x1.000 | x1.000 | x1.089 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.384 | 0.383 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.052 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.193 | 0.193 | x1.000 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.841 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.179 | 0.179 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.847 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.101 | 0.100 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.827 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.0708 | 0.0709 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.073 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.0656 | 0.0655 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.414 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.0627 | 0.0629 | x1.004 | level | 0 of 4 | - | - | x1.003 | x1.000 | x0.913 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.0622 | 0.0621 | x0.999 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.526 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.0488 | 0.0486 | x0.996 | level | 2 of 4 | - | - | x0.997 | x1.002 | x0.963 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.0439 | 0.0435 | x0.989 | level | 3 of 4 | - | - | x0.989 | x0.996 | x0.981 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.0364 | 0.0365 | x1.004 | level | 1 of 4 | - | - | x0.999 | x1.004 | x0.977 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.0328 | 0.0324 | x0.988 | level | 4 of 4 | - | - | x0.990 | x0.974 | x0.979 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.0310 | 0.0310 | x0.999 | level | 2 of 4 | - | - | x0.997 | x0.999 | x0.989 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.0296 | 0.0293 | x0.992 | level | 1 of 4 | - | - | x0.987 | x0.987 | x0.992 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.0699 | 0.0706 | x1.010 | level | 0 of 4 | - | - | x1.010 | x0.998 | x1.004 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.0739 | 0.0749 | x1.014 | level | 1 of 4 | - | - | x1.014 | x0.999 | x1.005 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.0742 | 0.0752 | x1.014 | level | 1 of 4 | - | - | x1.014 | x0.996 | x1.004 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 167.307 | 184.691 | x1.104 | level | 3 of 4 | - | - | x0.982 | x0.946 | x1.112 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 84.017 | 83.312 | x0.992 | level | 2 of 4 | - | - | x0.992 | x1.002 | x2.378 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 73.302 | 72.371 | x0.987 | level | 2 of 4 | - | - | x0.990 | x1.002 | x0.988 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 43.519 | 42.483 | x0.976 | level | 4 of 4 | - | - | x0.987 | x1.002 | x0.766 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 37.375 | 36.996 | x0.990 | level | 3 of 4 | - | - | x0.991 | x1.002 | x0.840 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 23.931 | 22.642 | x0.946 | level | 4 of 4 | - | - | x0.964 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 21.331 | 20.513 | x0.962 | level | 3 of 4 | - | - | x0.973 | x1.001 | x0.933 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 12.703 | 11.874 | x0.935 | level | 3 of 4 | - | - | x0.959 | x1.001 | x1.133 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 11.691 | 11.009 | x0.942 | level | 3 of 4 | - | - | x0.960 | x1.001 | x1.204 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 8.867 | 8.443 | x0.952 | level | 3 of 4 | - | - | x0.966 | x1.001 | x1.456 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 7.612 | 7.376 | x0.969 | level | 3 of 4 | - | - | x0.976 | x1.001 | x4.840 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 6.961 | 6.783 | x0.974 | level | 3 of 4 | - | - | x0.979 | x1.001 | x0.582 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 6.053 | 5.973 | x0.987 | level | 3 of 4 | - | - | x0.989 | x1.001 | x0.870 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 5.690 | 5.656 | x0.994 | level | 3 of 4 | - | - | x0.995 | x1.001 | x1.038 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 5.458 | 5.447 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.723 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 5.361 | 5.363 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.560 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 5.343 | 5.332 | x0.998 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.009 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 5.442 | 5.388 | x0.990 | level | 4 of 4 | - | - | x0.996 | x1.000 | x0.881 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 2.832 | 2.829 | x0.999 | level | 3 of 4 | - | - | x0.998 | x0.997 | x0.982 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 2.432 | 2.428 | x0.998 | level | 2 of 4 | - | - | x1.003 | x1.008 | x0.994 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 2.230 | 2.210 | x0.991 | level | 3 of 4 | - | - | x0.991 | x0.996 | x0.986 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 1.880 | 1.865 | x0.992 | level | 3 of 4 | - | - | x0.991 | x0.996 | x0.980 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 1.854 | 1.865 | x1.006 | level | 2 of 4 | - | - | x1.005 | x1.002 | x0.993 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 2.383 | 2.396 | x1.005 | level | 1 of 4 | - | - | x1.006 | x1.018 | x0.985 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 0.362 | 0.361 | x0.999 | level | 2 of 4 | x0.993 | - | x0.999 | x1.000 | x1.008 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.179 | 0.177 | x0.992 | level | 3 of 4 | x1.016 | - | x0.991 | x1.000 | x1.006 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.0945 | 0.0938 | x0.992 | level | 2 of 4 | x0.995 | - | x0.993 | x1.000 | x0.993 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.0516 | 0.0499 | x0.967 | level | 2 of 4 | x0.983 | - | x0.967 | x1.000 | x1.008 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.0405 | 0.0404 | x0.998 | level | 3 of 4 | x0.966 | - | x0.997 | x1.000 | x1.001 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0357 | 0.0350 | x0.981 | level | 3 of 4 | x0.961 | - | x0.988 | x1.000 | x0.977 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0298 | 0.0296 | x0.996 | level | 2 of 4 | x0.993 | - | x0.999 | x1.000 | x0.998 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0277 | 0.0283 | x1.023 | level | 1 of 4 | x1.018 | - | x1.026 | x1.000 | x1.007 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0261 | 0.0282 | x1.079 | level | 0 of 4 | x1.074 | - | x1.083 | x1.000 | x1.023 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0244 | 0.0246 | x1.008 | level | 1 of 4 | x0.985 | - | x1.007 | x1.000 | x0.999 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0250 | 0.0254 | x1.013 | level | 0 of 4 | x1.007 | - | x1.010 | x1.000 | x1.002 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0256 | 0.0259 | x1.011 | level | 1 of 4 | x0.965 | - | x1.008 | x1.000 | x1.013 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.0313 | 0.0315 | x1.007 | level | 0 of 4 | x0.995 | - | x1.010 | x1.000 | x1.003 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 2.864 | 2.848 | x0.994 | level | 2 of 4 | x1.003 | - | x0.997 | x1.000 | x1.026 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 1.900 | 1.876 | x0.987 | level | 4 of 4 | x0.969 | - | x0.986 | x1.000 | x0.991 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 2.133 | 2.120 | x0.994 | level | 3 of 4 | x0.998 | - | x0.995 | x1.000 | x0.978 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 1.885 | 1.860 | x0.987 | level | 3 of 4 | x0.996 | - | x0.987 | x1.001 | x1.021 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 2.067 | 2.106 | x1.019 | level | 0 of 4 | x1.038 | - | x1.008 | x1.000 | x0.985 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 2.140 | 2.128 | x0.994 | level | 2 of 4 | x1.007 | - | x0.978 | x1.000 | x1.014 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 1.808 | 1.752 | x0.969 | level | 2 of 4 | x0.990 | - | x0.973 | x0.999 | x0.956 |
| blake3-servil-mt / solo / LentMessages / 64 B | 0.748 | 0.749 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.990 | x1.061 |
| blake3-servil-mt / solo / LentMessages / 128 B | 0.858 | 0.858 | x1.001 | level | 1 of 4 | x1.001 | - | x1.000 | x0.994 | x2.090 |
| blake3-servil-mt / solo / LentMessages / 256 B | 0.916 | 0.916 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.997 | x0.791 |
| blake3-servil-mt / solo / LentMessages / 512 B | 0.944 | 0.944 | x1.000 | level | 0 of 4 | x1.000 | - | x1.000 | x0.998 | x0.556 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 0.963 | 0.963 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x0.999 | x0.589 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.285 | 0.285 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | x0.572 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.0911 | 0.0910 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x1.211 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.0654 | 0.0652 | x0.998 | level | 4 of 4 | x0.998 | - | x0.997 | x1.000 | x1.041 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.0615 | 0.0621 | x1.009 | level | 1 of 4 | x1.009 | - | x1.010 | x1.000 | x3.912 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.0374 | 0.0385 | x1.028 | level | 2 of 4 | x1.020 | - | x0.988 | x1.030 | x0.990 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.0321 | 0.0332 | x1.033 | level | 0 of 4 | x1.023 | - | x1.001 | x1.003 | x0.983 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.0296 | 0.0297 | x1.001 | level | 2 of 4 | x1.007 | - | x0.997 | x1.004 | x0.999 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.0735 | 0.0746 | x1.015 | level | 2 of 4 | x1.002 | - | x1.015 | x0.999 | x1.003 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.109 | 0.109 | x0.996 | level | 4 of 4 | x0.996 | - | x0.996 | x1.000 | x0.983 |
| blake3-servil-mt / solo / Collection / git objects | 0.0173 | 0.0177 | x1.023 | level | 1 of 4 | x1.006 | - | x1.015 | x0.998 | x1.006 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0175 | 0.0174 | x0.995 | level | 2 of 4 | x0.990 | - | x1.009 | x1.013 | x1.019 |
| blake3-servil-mt / solo / LentBatches / 16 | 6.062 | 6.114 | x1.009 | level | 2 of 4 | x1.009 | - | x1.008 | x1.002 | x0.779 |
| blake3-servil-mt / solo / LentBatches / 64 | 5.380 | 5.350 | x0.994 | level | 2 of 4 | x0.994 | - | x0.995 | x1.001 | x0.619 |
| blake3-servil-mt / solo / LentBatches / 256 | 5.297 | 5.311 | x1.003 | level | 2 of 4 | x1.003 | - | x1.002 | x1.000 | x1.803 |
| blake3-servil-mt / solo / LentBatches / 1024 | 5.622 | 5.637 | x1.003 | level | 1 of 4 | x1.003 | - | x1.002 | x1.000 | x4.318 |
| blake3-servil-mt / solo / LentBatches / 4096 | 5.504 | 5.534 | x1.005 | level | 1 of 4 | x1.006 | - | x1.005 | x1.000 | x0.720 |
| blake3-servil-mt / solo / LentBatches / 16384 | 2.660 | 2.809 | x1.056 | level | 0 of 4 | x1.049 | - | x0.986 | x1.001 | x0.987 |
| blake3-servil-mt / solo / LentBatches / 65536 | 2.298 | 2.278 | x0.991 | level | 2 of 4 | x0.990 | - | x1.001 | x1.003 | x1.000 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.0351 | 0.0354 | x1.011 | level | 1 of 4 | x1.004 | - | x1.018 | x1.000 | x0.995 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.0331 | 0.0331 | x1.002 | level | 2 of 4 | x0.987 | - | x0.997 | x1.001 | x0.997 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.0995 | 0.0996 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x3.640 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.0561 | 0.0573 | x1.023 | level | 1 of 4 | x1.016 | - | x0.997 | x0.996 | x1.022 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.0458 | 0.0464 | x1.012 | level | 2 of 4 | x1.021 | - | x0.999 | x1.008 | x0.932 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.0414 | 0.0407 | x0.984 | level | 3 of 4 | x0.997 | - | x0.983 | x0.997 | x0.930 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.0904 | 0.0903 | x0.998 | level | 3 of 4 | x0.999 | - | x0.998 | x1.000 | x1.000 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.0779 | 0.0803 | x1.031 | level | 0 of 4 | x1.030 | - | x0.993 | x0.994 | x1.001 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.180 | 0.176 | x0.980 | level | 3 of 4 | x1.004 | - | x0.980 | x1.001 | x1.011 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.271 | 0.270 | x0.995 | level | 4 of 4 | x0.998 | - | x0.996 | x0.996 | x0.916 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.0592 | 0.0599 | x1.011 | level | 2 of 4 | x1.014 | - | x0.992 | x1.001 | x0.965 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.147 | 0.149 | x1.013 | level | 1 of 4 | x0.993 | - | x1.012 | x1.006 | x0.995 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 0.281 | 0.287 | x1.021 | level | 1 of 4 | - | - | x1.034 | x1.021 | x1.028 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.142 | 0.141 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.011 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.239 | 0.244 | x1.023 | level | 2 of 4 | - | - | x1.016 | x0.984 | x0.967 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.182 | 0.181 | x0.996 | level | 2 of 4 | - | - | x0.990 | x1.000 | x1.096 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.200 | 0.211 | x1.055 | level | 1 of 4 | - | - | x1.076 | x0.986 | x1.012 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.134 | 0.132 | x0.988 | level | 3 of 4 | - | - | x0.990 | x1.000 | x1.015 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.0280 | 0.0278 | x0.993 | level | 2 of 4 | x0.997 | - | x0.992 | x0.999 | x1.006 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.0922 | 0.0922 | x1.000 | level | 1 of 4 | x1.004 | - | x1.010 | x1.000 | x1.003 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 1 of 4 | x1.007 | - | x0.993 | x1.000 | x0.971 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 8.808 | 10.309 | x1.170 | level | 2 of 4 | - | - | x1.121 | x1.007 | x0.973 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 1.738 | 1.751 | x1.008 | level | 3 of 4 | - | - | x1.015 | x1.000 | x0.986 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 0.564 | 0.580 | x1.029 | level | 3 of 4 | - | - | x1.037 | x1.001 | x1.008 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 0.780 | 0.780 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.189 |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 0.990 | 0.990 | x1.000 | level | 0 of 4 | x1.000 | - | x1.000 | x0.999 | x1.198 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.290 | 0.290 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.000 | x1.085 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 4.146 | 4.136 | x0.997 | level | 1 of 4 | x0.999 | - | x1.001 | x1.000 | x1.005 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.0643 | 0.0622 | x0.968 | level | 3 of 4 | x0.944 | - | x0.971 | x1.000 | x0.988 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0245 | 0.0247 | x1.008 | level | 0 of 4 | x1.007 | - | x1.004 | x1.000 | x0.999 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 0.293 | 0.290 | x0.991 | level | 2 of 4 | x0.986 | - | x0.990 | x1.000 | x0.983 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0210 | 0.0211 | x1.003 | level | 2 of 4 | x1.069 | - | x1.000 | x1.001 | x0.980 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00797 | 0.00794 | x0.995 | level | 3 of 4 | x1.005 | - | x0.998 | x1.000 | x0.906 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 0.338 | 0.344 | x1.018 | level | 2 of 4 | - | - | x1.017 | x1.000 | x0.982 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.170 | 0.171 | x1.005 | level | 1 of 4 | - | - | x1.007 | x1.000 | x0.984 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.0959 | 0.0959 | x1.000 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.985 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.0622 | 0.0599 | x0.964 | level | 3 of 4 | - | - | x0.953 | x1.000 | x1.030 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.0503 | 0.0490 | x0.975 | level | 2 of 4 | - | - | x0.967 | x1.000 | x1.040 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.0651 | 0.0578 | x0.887 | level | 4 of 4 | - | - | x0.928 | x0.913 | x0.981 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.0393 | 0.0368 | x0.936 | level | 4 of 4 | - | - | x0.964 | x0.997 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0329 | 0.0334 | x1.013 | level | 1 of 4 | - | - | x1.019 | x1.000 | x1.021 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0327 | 0.0329 | x1.008 | level | 1 of 4 | - | - | x1.016 | x1.000 | x1.038 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0329 | 0.0334 | x1.014 | level | 2 of 4 | - | - | x1.012 | x0.997 | x1.004 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.0341 | 0.0330 | x0.969 | level | 3 of 4 | - | - | x0.969 | x1.000 | x0.998 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.0407 | 0.0404 | x0.991 | level | 2 of 4 | - | - | x0.990 | x1.000 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.0462 | 0.0452 | x0.978 | level | 2 of 4 | - | - | x0.975 | x1.000 | x1.026 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 3.487 | 3.523 | x1.010 | level | 2 of 4 | - | - | x1.013 | x1.000 | x1.006 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 2.541 | 2.506 | x0.986 | level | 2 of 4 | - | - | x0.983 | x1.000 | x0.980 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 2.635 | 2.563 | x0.973 | level | 3 of 4 | - | - | x0.966 | x0.999 | x1.031 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 2.389 | 2.404 | x1.006 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.020 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 2.840 | 2.827 | x0.995 | level | 3 of 4 | - | - | x1.005 | x1.005 | x0.998 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 2.538 | 2.578 | x1.016 | level | 1 of 4 | - | - | x0.999 | x1.005 | x1.001 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 2.477 | 2.622 | x1.058 | level | 0 of 4 | - | - | x1.045 | x1.002 | x1.066 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 0.749 | 0.748 | x0.998 | level | 4 of 4 | - | - | x0.998 | x0.990 | x1.216 |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 0.858 | 0.858 | x1.001 | level | 0 of 4 | - | - | x1.001 | x0.994 | x1.177 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 0.916 | 0.917 | x1.000 | level | 0 of 4 | - | - | x1.000 | x0.997 | x1.202 |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 0.944 | 0.944 | x1.000 | level | 0 of 4 | - | - | x1.000 | x0.998 | x1.188 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 0.963 | 0.963 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.999 | x1.023 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.285 | 0.285 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.067 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.0911 | 0.0911 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.025 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.0654 | 0.0654 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.918 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.0615 | 0.0616 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.834 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.0470 | 0.0449 | x0.955 | level | 3 of 4 | - | - | x0.995 | x0.988 | x0.995 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.0378 | 0.0381 | x1.008 | level | 1 of 4 | - | - | x0.997 | x1.007 | x0.976 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.0735 | 0.0737 | x1.003 | level | 2 of 4 | - | - | x1.004 | x0.988 | x1.031 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.130 | 0.131 | x1.003 | level | 1 of 4 | - | - | x1.000 | x1.014 | x1.004 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.109 | 0.109 | x0.995 | level | 4 of 4 | - | - | x0.995 | x1.000 | x0.984 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0415 | 0.0403 | x0.970 | level | 2 of 4 | - | - | x0.937 | x0.945 | x0.953 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0371 | 0.0369 | x0.992 | level | 3 of 4 | - | - | x1.095 | x1.075 | x1.061 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 6.081 | 6.138 | x1.009 | level | 1 of 4 | - | - | x1.010 | x1.002 | x0.968 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 5.385 | 5.344 | x0.992 | level | 3 of 4 | - | - | x0.992 | x1.001 | x0.850 |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 5.285 | 5.264 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.963 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 5.628 | 5.628 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.969 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 5.490 | 5.483 | x0.999 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.857 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 2.942 | 3.086 | x1.049 | level | 1 of 4 | - | - | x1.001 | x0.995 | x1.002 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 2.544 | 2.559 | x1.006 | level | 3 of 4 | - | - | x1.012 | x0.994 | x1.013 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.0523 | 0.0520 | x0.994 | level | 3 of 4 | - | - | x0.985 | x1.000 | x1.026 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.0507 | 0.0493 | x0.973 | level | 3 of 4 | - | - | x0.968 | x1.000 | x1.033 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.0998 | 0.0997 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.193 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.0636 | 0.0622 | x0.977 | level | 3 of 4 | - | - | x1.007 | x1.007 | x1.008 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.0499 | 0.0485 | x0.972 | level | 3 of 4 | - | - | x1.012 | x1.013 | x1.053 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.120 | 0.119 | x0.998 | level | 2 of 4 | - | - | x0.988 | x0.993 | x0.990 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.183 | 0.183 | x1.000 | level | 3 of 4 | - | - | x0.996 | x1.009 | x1.000 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.0963 | 0.0946 | x0.982 | level | 3 of 4 | - | - | x0.995 | x1.000 | x1.015 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.347 | 0.340 | x0.980 | level | 3 of 4 | - | - | x0.998 | x0.919 | x0.989 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.541 | 0.540 | x0.999 | level | 3 of 4 | - | - | x0.970 | x1.063 | x1.032 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.0698 | 0.0704 | x1.008 | level | 2 of 4 | - | - | x1.009 | x1.004 | x1.010 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.279 | 0.278 | x0.999 | level | 3 of 4 | - | - | x1.012 | x1.000 | x1.002 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.0415 | 0.0448 | x1.078 | level | 2 of 4 | - | - | x1.090 | x0.997 | x0.949 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.0923 | 0.0923 | x1.000 | level | 2 of 4 | - | - | x1.018 | x1.000 | x0.996 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 1 of 4 | - | - | x0.957 | x0.995 | x0.909 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 0.781 | 0.781 | x1.001 | level | 0 of 4 | - | - | x1.000 | x1.000 | x1.148 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 0.990 | 0.990 | x1.001 | level | 0 of 4 | - | - | x1.000 | x0.999 | x1.047 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.290 | 0.290 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.000 | x1.037 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 4.065 | 4.129 | x1.016 | level | 2 of 4 | - | - | x0.993 | x1.000 | x1.003 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.0747 | 0.0712 | x0.953 | level | 3 of 4 | - | - | x1.012 | x1.037 | x0.982 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0329 | 0.0328 | x0.996 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.002 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 0.291 | 0.294 | x1.008 | level | 2 of 4 | - | - | x1.006 | x1.000 | x0.994 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0400 | 0.0428 | x1.068 | level | 2 of 4 | - | - | x1.163 | x1.115 | x0.986 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.0152 | 0.0147 | x0.969 | level | 3 of 4 | - | - | x0.947 | x0.949 | x0.892 |
