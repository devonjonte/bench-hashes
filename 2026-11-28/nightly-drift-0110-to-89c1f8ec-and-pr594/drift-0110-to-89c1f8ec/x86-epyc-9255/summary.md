# Nightly drift check: e1966b498bc7 -> 89c1f8ec2af5

- Host: electric-rhino
- Experiment: `bench=3f119a507807078649d8700112994fce24666868|base=e1966b498bc769db3d51451a4ddc8188a19ed593|target=89c1f8ec2af5fcd2ad09bb338f8e2138304643b8|cells=all|layouts=default`
- bench-hashes: `3f119a507807078649d8700112994fce24666868`
- BLAKE3-Servil base: `e1966b498bc769db3d51451a4ddc8188a19ed593`
- BLAKE3-Servil target: `89c1f8ec2af5fcd2ad09bb338f8e2138304643b8`
- Scope: `--cells all` (layouts: default)
- Deciding stage: stage 2 (kept-drift/second)
- Verdict: **no regression** (exit `0`)

## Stage 2 (deciding, kept-drift/second)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / ManyMessages / 1 | 444.901 | 465.759 | x1.047 | level | 27 of 64 | - | - | x1.039 | x1.008 | x1.022 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 198.722 | 201.598 | x1.014 | level | 14 of 64 | - | - | x1.007 | x1.010 | - |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.940 | 0.948 | x1.008 | level | 3 of 64 | x1.008 | - | x1.005 | x1.012 | x0.842 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.951 | 0.955 | x1.004 | level | 4 of 64 | x1.004 | - | x1.003 | x1.013 | x0.945 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.909 | 0.912 | x1.004 | level | 3 of 64 | x1.004 | - | x1.004 | x1.015 | x1.093 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0452 | 0.0446 | x0.987 | level | 40 of 64 | x0.997 | - | x0.988 | x0.986 | x1.014 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 3.709 | 3.635 | x0.980 | level | 40 of 64 | x1.034 | - | x0.979 | x0.964 | x1.024 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0359 | 0.0361 | x1.007 | level | 28 of 64 | x1.045 | - | x1.006 | x0.970 | x1.004 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.0888 | 0.0930 | x1.047 | level | 20 of 64 | - | - | x1.016 | x0.995 | x1.008 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 4.222 | 4.239 | x1.004 | level | 32 of 64 | - | - | x0.999 | x0.964 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0797 | 0.0791 | x0.993 | level | 35 of 64 | - | - | x0.955 | x0.966 | x0.979 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 KiB | 0.0833 | 0.0817 | x0.980 | level | 32 of 64 | - | - | x0.979 | x0.988 | x1.006 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16 | 9.323 | 9.029 | x0.968 | level | 41 of 64 | - | - | x0.965 | x0.964 | x0.993 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 4 KiB | 0.0669 | 0.0648 | x0.969 | level | 58 of 64 | - | - | x0.952 | x0.977 | x0.967 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 5.570 | 5.549 | x0.996 | level | 1 of 4 | - | - | x0.990 | x0.999 | x1.110 |
| blake3-servil-st / solo / OneMessage / 128 B | 3.648 | 3.411 | x0.935 | level | 3 of 4 | - | - | x0.953 | x1.003 | x1.071 |
| blake3-servil-st / solo / OneMessage / 256 B | 2.578 | 2.427 | x0.941 | level | 4 of 4 | - | - | x0.942 | x1.003 | x1.065 |
| blake3-servil-st / solo / OneMessage / 512 B | 1.966 | 1.981 | x1.008 | level | 2 of 4 | - | - | x0.995 | x0.998 | x1.053 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 1.675 | 1.652 | x0.986 | level | 3 of 4 | - | - | x0.980 | x1.001 | x1.054 |
| blake3-servil-st / solo / OneMessage / 1536 B | 1.511 | 1.551 | x1.027 | level | 1 of 4 | - | - | x1.017 | x0.995 | x1.022 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 1.029 | 1.035 | x1.006 | level | 2 of 4 | - | - | x1.003 | x0.999 | x1.008 |
| blake3-servil-st / solo / OneMessage / 2304 B | 1.171 | 1.202 | x1.026 | level | 2 of 4 | - | - | x1.009 | x1.000 | x1.002 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 0.825 | 0.831 | x1.007 | level | 1 of 4 | - | - | x0.998 | x0.996 | x1.011 |
| blake3-servil-st / solo / OneMessage / 3839 B | 0.820 | 0.837 | x1.020 | level | 1 of 4 | - | - | x1.019 | x0.998 | x1.012 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 0.587 | 0.577 | x0.984 | level | 2 of 4 | - | - | x0.978 | x0.998 | x1.041 |
| blake3-servil-st / solo / OneMessage / 4470 B | 0.683 | 0.695 | x1.017 | level | 1 of 4 | - | - | x1.008 | x0.998 | x1.045 |
| blake3-servil-st / solo / OneMessage / 7935 B | 0.596 | 0.602 | x1.010 | level | 1 of 4 | - | - | x1.004 | x0.999 | x1.023 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 0.439 | 0.441 | x1.004 | level | 1 of 4 | - | - | x0.991 | x1.000 | x1.017 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 0.309 | 0.303 | x0.980 | level | 3 of 4 | - | - | x0.971 | x0.999 | x1.034 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 0.206 | 0.194 | x0.944 | level | 4 of 4 | - | - | x0.941 | x1.000 | x1.029 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 0.155 | 0.149 | x0.961 | level | 4 of 4 | - | - | x0.965 | x1.000 | x1.063 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.127 | 0.124 | x0.978 | level | 4 of 4 | - | - | x0.972 | x1.000 | x1.047 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.114 | 0.113 | x0.985 | level | 4 of 4 | - | - | x0.986 | x1.000 | x1.026 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.103 | 0.102 | x0.991 | level | 3 of 4 | - | - | x0.990 | x1.000 | x1.060 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.0978 | 0.0980 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.060 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.0982 | 0.0982 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.034 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.0999 | 0.0996 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.048 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.0983 | 0.0985 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.049 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.106 | 0.105 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.063 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.115 | 0.114 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.048 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.115 | 0.115 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.050 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.115 | 0.115 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.057 |
| blake3-servil-st / solo / ManyMessages / 1 | 416.653 | 458.127 | x1.100 | level | 0 of 4 | - | - | x1.053 | x1.010 | x1.123 |
| blake3-servil-st / solo / ManyMessages / 2 | 253.315 | 257.172 | x1.015 | level | 1 of 4 | - | - | x0.957 | x0.995 | x0.963 |
| blake3-servil-st / solo / ManyMessages / 3 | 211.776 | 212.088 | x1.001 | level | 2 of 4 | - | - | x0.961 | x0.994 | x0.977 |
| blake3-servil-st / solo / ManyMessages / 4 | 146.099 | 148.304 | x1.015 | level | 2 of 4 | - | - | x0.967 | x0.996 | x0.961 |
| blake3-servil-st / solo / ManyMessages / 6 | 120.231 | 121.571 | x1.011 | level | 2 of 4 | - | - | x0.965 | x1.002 | x0.969 |
| blake3-servil-st / solo / ManyMessages / 8 | 174.038 | 174.283 | x1.001 | level | 1 of 4 | - | - | x0.983 | x1.002 | x1.004 |
| blake3-servil-st / solo / ManyMessages / 12 | 128.081 | 125.527 | x0.980 | level | 3 of 4 | - | - | x0.958 | x1.000 | x0.991 |
| blake3-servil-st / solo / ManyMessages / 16 | 102.837 | 101.731 | x0.989 | level | 2 of 4 | - | - | x0.981 | x0.997 | x0.988 |
| blake3-servil-st / solo / ManyMessages / 24 | 99.501 | 103.655 | x1.042 | level | 1 of 4 | - | - | x1.032 | x0.997 | x0.991 |
| blake3-servil-st / solo / ManyMessages / 32 | 50.444 | 48.168 | x0.955 | level | 3 of 4 | - | - | x0.947 | x0.998 | x0.986 |
| blake3-servil-st / solo / ManyMessages / 48 | 37.101 | 34.205 | x0.922 | level | 3 of 4 | - | - | x0.920 | x0.997 | x0.983 |
| blake3-servil-st / solo / ManyMessages / 64 | 29.597 | 27.824 | x0.940 | level | 3 of 4 | - | - | x0.934 | x0.999 | x0.990 |
| blake3-servil-st / solo / ManyMessages / 128 | 19.232 | 19.332 | x1.005 | level | 3 of 4 | - | - | x0.979 | x0.999 | x0.985 |
| blake3-servil-st / solo / ManyMessages / 256 | 14.139 | 14.050 | x0.994 | level | 3 of 4 | - | - | x0.987 | x1.000 | x1.020 |
| blake3-servil-st / solo / ManyMessages / 512 | 11.183 | 11.617 | x1.039 | level | 3 of 4 | - | - | x0.988 | x1.000 | x0.989 |
| blake3-servil-st / solo / ManyMessages / 1024 | 9.741 | 9.533 | x0.979 | level | 4 of 4 | - | - | x0.977 | x1.000 | x0.999 |
| blake3-servil-st / solo / ManyMessages / 2048 | 9.045 | 8.900 | x0.984 | level | 3 of 4 | - | - | x0.982 | x1.000 | x0.932 |
| blake3-servil-st / solo / ManyMessages / 4096 | 8.812 | 8.624 | x0.979 | level | 3 of 4 | - | - | x0.983 | x1.000 | x0.958 |
| blake3-servil-st / solo / ManyMessages / 8192 | 8.158 | 8.182 | x1.003 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.948 |
| blake3-servil-st / solo / ManyMessages / 16384 | 7.848 | 7.836 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.985 |
| blake3-servil-st / solo / ManyMessages / 32768 | 7.867 | 7.856 | x0.999 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 65536 | 7.985 | 7.951 | x0.996 | level | 4 of 4 | - | - | x0.996 | x1.000 | x1.036 |
| blake3-servil-st / solo / ManyMessages / 131072 | 8.387 | 8.344 | x0.995 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.991 |
| blake3-servil-st / solo / ManyMessages / 262144 | 8.740 | 8.752 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.001 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 1839.124 | 1863.745 | x1.013 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.042 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 1635.046 | 663.005 | x0.405 | faster | 4 of 4 | - | - | x0.412 | x0.575 | x1.400 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 567.806 | 555.600 | x0.979 | level | 4 of 4 | - | - | x0.977 | x0.998 | x1.028 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 520.173 | 516.842 | x0.994 | level | 4 of 4 | - | - | x0.994 | x0.998 | x0.952 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 3.036 | 3.043 | x1.002 | level | 2 of 4 | - | - | x1.009 | x1.008 | x1.072 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 2.124 | 2.126 | x1.001 | level | 1 of 4 | - | - | x1.006 | x1.006 | x1.095 |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 1.765 | 1.768 | x1.002 | level | 2 of 4 | - | - | x1.005 | x1.004 | x1.631 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 1.638 | 1.610 | x0.983 | level | 3 of 4 | - | - | x1.000 | x1.003 | x1.225 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 1.544 | 1.533 | x0.993 | level | 3 of 4 | - | - | x0.998 | x1.002 | x0.649 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 1.160 | 1.183 | x1.020 | level | 1 of 4 | - | - | x1.000 | x0.998 | x0.712 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 0.851 | 0.867 | x1.019 | level | 1 of 4 | - | - | x0.999 | x1.001 | x1.122 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 0.969 | 0.963 | x0.994 | level | 2 of 4 | - | - | x0.993 | x1.002 | x0.447 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 0.623 | 0.626 | x1.005 | level | 1 of 4 | - | - | x1.000 | x1.001 | x3.171 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 0.515 | 0.514 | x0.998 | level | 2 of 4 | - | - | x1.004 | x1.001 | x2.670 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 0.471 | 0.469 | x0.994 | level | 1 of 4 | - | - | x0.998 | x1.001 | x1.449 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 0.582 | 0.580 | x0.996 | level | 1 of 4 | - | - | x1.002 | x1.001 | x2.226 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 0.295 | 0.293 | x0.993 | level | 3 of 4 | - | - | x0.999 | x1.001 | x1.241 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 0.275 | 0.272 | x0.986 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.313 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 0.154 | 0.153 | x0.992 | level | 2 of 4 | - | - | x1.005 | x1.001 | x1.268 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 0.108 | 0.107 | x0.983 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.910 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.0998 | 0.0978 | x0.981 | level | 4 of 4 | - | - | x0.990 | x1.000 | x0.233 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.0938 | 0.0934 | x0.996 | level | 2 of 4 | - | - | x0.985 | x1.000 | x0.201 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.0910 | 0.0917 | x1.008 | level | 2 of 4 | - | - | x0.989 | x1.000 | x0.494 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.0956 | 0.0977 | x1.021 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.079 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.0939 | 0.0951 | x1.013 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.991 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.0882 | 0.0883 | x1.002 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.960 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.0874 | 0.0874 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.945 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.0873 | 0.0872 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.953 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.0882 | 0.0884 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.985 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.114 | 0.114 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.055 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.115 | 0.115 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.044 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.115 | 0.115 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.066 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 207.519 | 206.996 | x0.997 | level | 2 of 4 | - | - | x1.003 | x1.012 | x0.806 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 104.807 | 108.189 | x1.032 | level | 0 of 4 | - | - | x1.005 | x1.000 | x2.171 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 90.653 | 93.141 | x1.027 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.900 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 54.845 | 55.433 | x1.011 | level | 1 of 4 | - | - | x1.001 | x1.001 | x0.195 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 51.379 | 50.860 | x0.990 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.112 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 33.675 | 33.846 | x1.005 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.841 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 31.549 | 31.733 | x1.006 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.521 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 18.174 | 18.700 | x1.029 | level | 2 of 4 | - | - | x1.006 | x1.000 | x0.423 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 17.271 | 17.182 | x0.995 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.577 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 12.982 | 13.130 | x1.011 | level | 2 of 4 | - | - | x1.017 | x1.000 | x2.580 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 11.368 | 11.380 | x1.001 | level | 2 of 4 | - | - | x1.013 | x1.000 | x2.039 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 10.569 | 10.571 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.120 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 9.216 | 9.348 | x1.014 | level | 1 of 4 | - | - | x1.006 | x1.000 | x0.628 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 8.726 | 8.758 | x1.004 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.676 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 8.342 | 8.324 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.160 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 8.116 | 8.088 | x0.997 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.161 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 8.051 | 8.012 | x0.995 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.029 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 8.037 | 7.950 | x0.989 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.919 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 8.206 | 8.175 | x0.996 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.913 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 7.897 | 7.826 | x0.991 | level | 4 of 4 | - | - | x0.998 | x1.000 | x0.967 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 7.467 | 7.465 | x1.000 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.959 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 7.429 | 7.416 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.982 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 7.450 | 7.427 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.977 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 8.006 | 7.976 | x0.996 | level | 4 of 4 | - | - | x0.996 | x1.000 | x0.961 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 3.093 | 3.022 | x0.977 | level | 3 of 4 | - | - | x0.997 | x1.008 | x1.079 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 2.144 | 2.155 | x1.005 | level | 0 of 4 | - | - | x1.004 | x1.007 | x0.421 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.690 | 1.697 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.004 | x0.923 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.457 | 1.464 | x1.005 | level | 0 of 4 | - | - | x1.003 | x1.003 | x1.686 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.350 | 1.354 | x1.003 | level | 2 of 4 | - | - | x1.000 | x1.002 | x1.299 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 1.012 | 1.016 | x1.004 | level | 1 of 4 | - | - | x1.004 | x0.998 | x2.050 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.731 | 0.731 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.001 | x1.561 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.820 | 0.812 | x0.990 | level | 4 of 4 | - | - | x0.996 | x1.002 | x0.859 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.525 | 0.530 | x1.010 | level | 1 of 4 | - | - | x1.003 | x1.001 | x1.275 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.426 | 0.426 | x1.001 | level | 1 of 4 | - | - | x1.000 | x1.001 | x0.811 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.391 | 0.392 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.001 | x0.822 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.481 | 0.482 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.002 | x2.357 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.241 | 0.241 | x0.999 | level | 1 of 4 | - | - | x0.999 | x1.001 | x0.913 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.224 | 0.225 | x1.009 | level | 1 of 4 | - | - | x1.002 | x1.000 | - |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.126 | 0.126 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.001 | x1.224 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.0885 | 0.0884 | x0.999 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.400 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.0814 | 0.0810 | x0.995 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.560 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.0782 | 0.0777 | x0.994 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.048 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.0781 | 0.0771 | x0.988 | level | 3 of 4 | - | - | x0.990 | x1.000 | x0.659 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.0842 | 0.0844 | x1.002 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.047 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.0874 | 0.0871 | x0.996 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.977 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.0876 | 0.0876 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.987 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.0877 | 0.0875 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.969 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.0876 | 0.0875 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.973 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.0883 | 0.0882 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.114 | 0.114 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.058 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.115 | 0.115 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.046 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.116 | 0.115 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x1.075 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 207.770 | 205.264 | x0.988 | level | 2 of 4 | - | - | x0.999 | x1.013 | x1.029 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 104.333 | 104.428 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.001 | x0.695 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 90.657 | 91.289 | x1.007 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.359 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 54.008 | 53.889 | x0.998 | level | 2 of 4 | - | - | x1.003 | x1.000 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 46.671 | 46.117 | x0.988 | level | 4 of 4 | - | - | x1.000 | x1.000 | x0.665 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 28.339 | 28.591 | x1.009 | level | 2 of 4 | - | - | x1.002 | x1.000 | x2.021 |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 25.881 | 25.656 | x0.991 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.973 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 14.733 | 14.875 | x1.010 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.099 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 13.656 | 13.814 | x1.012 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.261 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 10.452 | 10.557 | x1.010 | level | 1 of 4 | - | - | x1.006 | x1.000 | x0.534 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 9.131 | 9.195 | x1.007 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.443 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 8.478 | 8.484 | x1.001 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.533 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 7.455 | 7.448 | x0.999 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.304 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 7.056 | 7.059 | x1.000 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.120 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 6.825 | 6.799 | x0.996 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.724 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 6.681 | 6.678 | x1.000 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.372 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 6.658 | 6.649 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.972 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 6.772 | 6.785 | x1.002 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.945 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 7.251 | 7.241 | x0.999 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.902 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 7.444 | 7.404 | x0.995 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.964 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 7.469 | 7.460 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.972 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 7.452 | 7.445 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.979 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 7.451 | 7.439 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.968 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 7.982 | 7.974 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.995 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.940 | 0.945 | x1.005 | level | 0 of 4 | x1.006 | - | x1.005 | x1.012 | x1.094 |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 1.079 | 1.081 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.007 | x0.864 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 1.152 | 1.155 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.004 | x0.764 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 1.188 | 1.191 | x1.002 | level | 0 of 4 | x1.002 | - | x1.001 | x1.002 | x0.192 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 1.212 | 1.213 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.001 | x1.198 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.001 | x0.219 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.114 | 0.114 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.035 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.0811 | 0.0808 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x0.576 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.0825 | 0.0824 | x0.999 | level | 2 of 4 | x0.999 | - | x0.998 | x1.000 | x0.986 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.0848 | 0.0842 | x0.993 | level | 2 of 4 | x0.993 | - | x1.003 | x1.000 | x1.084 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.0854 | 0.0860 | x1.006 | level | 2 of 4 | x1.006 | - | x1.002 | x1.000 | x1.028 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.0870 | 0.0855 | x0.983 | level | 3 of 4 | x0.983 | - | x0.995 | x1.000 | x1.005 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.0975 | 0.0972 | x0.997 | level | 2 of 4 | x0.997 | - | x0.997 | x1.000 | x1.010 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 7.577 | 7.632 | x1.007 | level | 1 of 4 | x1.007 | - | x1.008 | x0.998 | x0.641 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 6.643 | 6.654 | x1.002 | level | 1 of 4 | x1.002 | - | x1.003 | x0.999 | x1.808 |
| blake3-servil-st / solo / ContinuousBatches / 256 | 6.639 | 6.586 | x0.992 | level | 2 of 4 | x0.992 | - | x0.991 | x0.999 | x33.236 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 7.031 | 7.036 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x77.771 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 6.816 | 6.835 | x1.003 | level | 2 of 4 | x1.003 | - | x1.003 | x1.000 | x0.939 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 7.658 | 7.637 | x0.997 | level | 4 of 4 | x0.998 | - | x0.998 | x1.000 | x0.963 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 7.685 | 7.669 | x0.998 | level | 1 of 4 | x0.998 | - | x0.998 | x1.000 | x0.845 |
| blake3-servil-st / solo / LentMessages / 64 B | 0.940 | 0.945 | x1.005 | level | 0 of 4 | x1.006 | - | x1.005 | x1.012 | x1.094 |
| blake3-servil-st / solo / LentMessages / 128 B | 1.079 | 1.081 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.007 | x0.864 |
| blake3-servil-st / solo / LentMessages / 256 B | 1.152 | 1.155 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.004 | x0.764 |
| blake3-servil-st / solo / LentMessages / 512 B | 1.188 | 1.191 | x1.002 | level | 0 of 4 | x1.002 | - | x1.001 | x1.002 | x0.192 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 1.212 | 1.213 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.001 | x1.198 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.001 | x0.219 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.114 | 0.114 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.035 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.0811 | 0.0808 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x0.576 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.0760 | 0.0757 | x0.996 | level | 4 of 4 | x0.996 | - | x0.996 | x1.000 | x1.038 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.0862 | 0.0858 | x0.996 | level | 3 of 4 | x0.996 | - | x0.996 | x1.000 | x1.060 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.0861 | 0.0863 | x1.002 | level | 3 of 4 | x1.002 | - | x1.002 | x1.000 | x1.072 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.0917 | 0.0913 | x0.995 | level | 3 of 4 | x0.995 | - | x0.996 | x1.000 | x1.059 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.116 | 0.118 | x1.016 | level | 1 of 4 | x1.016 | - | x1.011 | x1.000 | x1.058 |
| blake3-servil-st / solo / Interleaved / 256 | 0.137 | 0.137 | x0.998 | level | 3 of 4 | x0.998 | - | x0.997 | x0.996 | x1.019 |
| blake3-servil-st / solo / Collection / git objects | 0.0983 | 0.0981 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x0.999 | x1.030 |
| blake3-servil-st / solo / Collection / Nix files | 0.0887 | 0.0887 | x0.999 | level | 2 of 4 | x0.999 | - | x0.997 | x0.999 | x1.040 |
| blake3-servil-st / solo / LentBatches / 16 | 7.577 | 7.632 | x1.007 | level | 1 of 4 | x1.007 | - | x1.008 | x0.998 | x0.641 |
| blake3-servil-st / solo / LentBatches / 64 | 6.643 | 6.654 | x1.002 | level | 1 of 4 | x1.002 | - | x1.003 | x0.999 | x1.808 |
| blake3-servil-st / solo / LentBatches / 256 | 6.639 | 6.586 | x0.992 | level | 2 of 4 | x0.992 | - | x0.991 | x0.999 | x33.236 |
| blake3-servil-st / solo / LentBatches / 1024 | 7.031 | 7.036 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x77.771 |
| blake3-servil-st / solo / LentBatches / 4096 | 6.816 | 6.835 | x1.003 | level | 2 of 4 | x1.003 | - | x1.003 | x1.000 | x0.939 |
| blake3-servil-st / solo / LentBatches / 16384 | 7.658 | 7.637 | x0.997 | level | 4 of 4 | x0.998 | - | x0.998 | x1.000 | x0.963 |
| blake3-servil-st / solo / LentBatches / 65536 | 7.685 | 7.669 | x0.998 | level | 1 of 4 | x0.998 | - | x0.998 | x1.000 | x0.845 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.136 | 0.136 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x1.020 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.146 | 0.146 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | x1.101 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.123 | 0.124 | x1.006 | level | 1 of 4 | x1.006 | - | x1.005 | x1.001 | x7.448 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.134 | 0.134 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.001 | x0.920 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.133 | 0.134 | x1.002 | level | 1 of 4 | x1.002 | - | x1.000 | x1.001 | x0.948 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.141 | 0.141 | x0.998 | level | 3 of 4 | x0.998 | - | x0.999 | x1.001 | x1.006 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.151 | 0.152 | x1.005 | level | 1 of 4 | x1.005 | - | x1.006 | x1.001 | x1.006 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 0.385 | 0.385 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.834 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 0.419 | 0.422 | x1.009 | level | 0 of 4 | x1.009 | - | x1.006 | x1.000 | x1.001 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 0.807 | 0.811 | x1.004 | level | 0 of 4 | x1.004 | - | x1.005 | x1.000 | x1.022 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.269 | 0.268 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x0.901 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.297 | 0.298 | x1.004 | level | 1 of 4 | x1.004 | - | x1.003 | x1.000 | x1.161 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.247 | 0.245 | x0.991 | level | 3 of 4 | - | - | x0.990 | x0.999 | x1.046 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.229 | 0.228 | x0.995 | level | 3 of 4 | - | - | x0.995 | x0.992 | x0.962 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.208 | 0.209 | x1.005 | level | 0 of 4 | - | - | x1.005 | x0.997 | x0.978 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.191 | 0.192 | x1.003 | level | 2 of 4 | - | - | x1.003 | x0.992 | x0.968 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.205 | 0.203 | x0.991 | level | 3 of 4 | - | - | x0.993 | x0.990 | x0.991 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.189 | 0.189 | x1.000 | level | 3 of 4 | - | - | x1.004 | x0.992 | x0.965 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.105 | 0.105 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x1.001 | x0.994 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.106 | 0.106 | x0.996 | level | 2 of 4 | x0.996 | - | x0.997 | x1.001 | x0.984 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 2 of 4 | x1.000 | - | x0.998 | x1.001 | x0.935 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 6.465 | 6.949 | x1.075 | level | 0 of 4 | - | - | x1.004 | x1.002 | x1.092 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 1.871 | 1.836 | x0.982 | level | 2 of 4 | - | - | x0.982 | x1.001 | x1.039 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 0.636 | 0.636 | x1.000 | level | 2 of 4 | - | - | x1.008 | x0.999 | x1.008 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.016 | 1.016 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.009 | x1.146 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 1.244 | 1.247 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.001 | x0.343 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.365 | 0.365 | x1.000 | level | 2 of 4 | x1.001 | - | x1.000 | x1.001 | x1.027 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.951 | 0.954 | x1.003 | level | 0 of 4 | x1.003 | - | x1.004 | x1.013 | x1.030 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.358 | 0.358 | x1.000 | level | 3 of 4 | x1.000 | - | x1.001 | x1.001 | x3.853 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.0839 | 0.0822 | x0.979 | level | 4 of 4 | x0.979 | - | x0.978 | x1.000 | x0.858 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.908 | 0.912 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.015 | x0.553 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.353 | 0.353 | x1.000 | level | 1 of 4 | x1.001 | - | x1.000 | x1.001 | x0.220 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.0692 | 0.0709 | x1.025 | level | 1 of 4 | x1.024 | - | x1.008 | x1.000 | x1.287 |
| blake3-servil-mt / solo / OneMessage / 64 B | 6.103 | 6.109 | x1.001 | level | 2 of 4 | - | - | x0.994 | x0.997 | x1.062 |
| blake3-servil-mt / solo / OneMessage / 128 B | 3.635 | 3.785 | x1.041 | level | 0 of 4 | - | - | x1.000 | x0.993 | x1.076 |
| blake3-servil-mt / solo / OneMessage / 256 B | 2.711 | 2.614 | x0.964 | level | 3 of 4 | - | - | x0.969 | x1.001 | x1.059 |
| blake3-servil-mt / solo / OneMessage / 512 B | 2.004 | 2.013 | x1.005 | level | 1 of 4 | - | - | x1.008 | x0.999 | x1.057 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 1.712 | 1.682 | x0.983 | level | 2 of 4 | - | - | x0.989 | x1.001 | x1.062 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 1.564 | 1.597 | x1.021 | level | 1 of 4 | - | - | x1.014 | x0.995 | x0.995 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 1.030 | 1.049 | x1.018 | level | 1 of 4 | - | - | x1.016 | x1.000 | x0.992 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 1.200 | 1.200 | x1.000 | level | 2 of 4 | - | - | x0.993 | x0.999 | x0.988 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 0.831 | 0.853 | x1.026 | level | 0 of 4 | - | - | x1.013 | x0.996 | x0.999 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 0.819 | 0.844 | x1.030 | level | 0 of 4 | - | - | x1.023 | x0.999 | x1.008 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 0.589 | 0.590 | x1.002 | level | 2 of 4 | - | - | x0.997 | x0.999 | x1.023 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 0.706 | 0.711 | x1.007 | level | 2 of 4 | - | - | x1.010 | x0.999 | x1.040 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 0.605 | 0.607 | x1.003 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.998 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 0.444 | 0.445 | x1.003 | level | 2 of 4 | - | - | x0.993 | x1.001 | x1.017 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 0.312 | 0.307 | x0.984 | level | 2 of 4 | - | - | x0.982 | x0.999 | x1.040 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 0.206 | 0.198 | x0.959 | level | 4 of 4 | - | - | x0.959 | x1.000 | x1.021 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 0.155 | 0.149 | x0.966 | level | 3 of 4 | - | - | x0.970 | x1.000 | x1.055 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.127 | 0.124 | x0.970 | level | 4 of 4 | - | - | x0.975 | x1.000 | x1.042 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.115 | 0.113 | x0.980 | level | 4 of 4 | - | - | x0.984 | x1.000 | x1.067 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.0704 | 0.0676 | x0.960 | level | 4 of 4 | - | - | x0.966 | x1.008 | x1.056 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.0539 | 0.0533 | x0.989 | level | 2 of 4 | - | - | x0.991 | x1.008 | x1.010 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.0655 | 0.0649 | x0.990 | level | 3 of 4 | - | - | x0.988 | x0.992 | x1.009 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.0716 | 0.0715 | x0.998 | level | 2 of 4 | - | - | x0.995 | x0.986 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.0429 | 0.0424 | x0.987 | level | 2 of 4 | - | - | x0.983 | x0.992 | x1.004 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.0697 | 0.0692 | x0.993 | level | 4 of 4 | - | - | x0.992 | x0.992 | x0.999 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.0362 | 0.0363 | x1.004 | level | 0 of 4 | - | - | x1.003 | x0.998 | x0.992 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.0340 | 0.0340 | x0.999 | level | 3 of 4 | - | - | x0.998 | x0.999 | x0.995 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.0356 | 0.0353 | x0.991 | level | 3 of 4 | - | - | x0.991 | x0.989 | x0.986 |
| blake3-servil-mt / solo / ManyMessages / 1 | 471.468 | 537.743 | x1.141 | level | 1 of 4 | - | - | x1.097 | x1.007 | x1.098 |
| blake3-servil-mt / solo / ManyMessages / 2 | 260.668 | 255.836 | x0.981 | level | 2 of 4 | - | - | x0.945 | x0.997 | x0.928 |
| blake3-servil-mt / solo / ManyMessages / 3 | 218.899 | 220.011 | x1.005 | level | 2 of 4 | - | - | x0.955 | x0.995 | x0.961 |
| blake3-servil-mt / solo / ManyMessages / 4 | 149.745 | 148.970 | x0.995 | level | 2 of 4 | - | - | x0.955 | x0.994 | x0.983 |
| blake3-servil-mt / solo / ManyMessages / 6 | 122.543 | 123.471 | x1.008 | level | 2 of 4 | - | - | x0.959 | x1.003 | x0.977 |
| blake3-servil-mt / solo / ManyMessages / 8 | 171.429 | 172.020 | x1.003 | level | 2 of 4 | - | - | x0.981 | x1.001 | x1.011 |
| blake3-servil-mt / solo / ManyMessages / 12 | 127.121 | 124.699 | x0.981 | level | 4 of 4 | - | - | x0.972 | x0.997 | x1.005 |
| blake3-servil-mt / solo / ManyMessages / 16 | 98.536 | 99.730 | x1.012 | level | 2 of 4 | - | - | x0.992 | x0.997 | x1.004 |
| blake3-servil-mt / solo / ManyMessages / 24 | 101.241 | 104.353 | x1.031 | level | 1 of 4 | - | - | x1.015 | x0.998 | x0.992 |
| blake3-servil-mt / solo / ManyMessages / 32 | 50.145 | 48.956 | x0.976 | level | 2 of 4 | - | - | x0.965 | x0.997 | x0.997 |
| blake3-servil-mt / solo / ManyMessages / 48 | 36.185 | 35.121 | x0.971 | level | 3 of 4 | - | - | x0.950 | x0.999 | x1.000 |
| blake3-servil-mt / solo / ManyMessages / 64 | 30.580 | 28.482 | x0.931 | level | 4 of 4 | - | - | x0.927 | x0.999 | x0.998 |
| blake3-servil-mt / solo / ManyMessages / 128 | 19.149 | 18.967 | x0.990 | level | 3 of 4 | - | - | x0.984 | x1.000 | x0.990 |
| blake3-servil-mt / solo / ManyMessages / 256 | 14.470 | 14.004 | x0.968 | level | 3 of 4 | - | - | x0.982 | x1.000 | x1.007 |
| blake3-servil-mt / solo / ManyMessages / 512 | 11.184 | 11.067 | x0.989 | level | 2 of 4 | - | - | x0.986 | x1.000 | x0.975 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 9.800 | 9.567 | x0.976 | level | 4 of 4 | - | - | x0.976 | x1.000 | x1.037 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 9.036 | 8.899 | x0.985 | level | 3 of 4 | - | - | x0.981 | x1.000 | x0.965 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 8.779 | 8.637 | x0.984 | level | 3 of 4 | - | - | x0.982 | x1.000 | x0.888 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 3.961 | 3.753 | x0.948 | level | 3 of 4 | - | - | x0.906 | x0.886 | x1.013 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 3.065 | 3.081 | x1.005 | level | 2 of 4 | - | - | x0.985 | x0.952 | x1.023 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 2.711 | 2.759 | x1.018 | level | 1 of 4 | - | - | x1.004 | x0.972 | x1.028 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 3.188 | 2.888 | x0.906 | level | 2 of 4 | - | - | x0.903 | x1.056 | x0.954 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 4.481 | 4.500 | x1.004 | level | 2 of 4 | - | - | x1.003 | x0.988 | x1.025 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 4.663 | 4.652 | x0.998 | level | 2 of 4 | - | - | x0.997 | x0.995 | x1.016 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 1857.438 | 1860.212 | x1.001 | level | 1 of 4 | - | - | x1.000 | x1.001 | x1.045 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 1641.646 | 657.726 | x0.401 | faster | 4 of 4 | - | - | x0.406 | x0.575 | x1.384 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 570.405 | 556.015 | x0.975 | level | 4 of 4 | - | - | x0.974 | x0.998 | x0.977 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 347.911 | 289.645 | x0.833 | level | 4 of 4 | - | - | x0.817 | x0.830 | x1.051 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 3.080 | 3.093 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.008 | x1.089 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 2.113 | 2.132 | x1.009 | level | 0 of 4 | - | - | x1.005 | x1.006 | x1.523 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 1.778 | 1.813 | x1.020 | level | 2 of 4 | - | - | x1.004 | x1.004 | x1.335 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 1.612 | 1.617 | x1.003 | level | 3 of 4 | - | - | x1.002 | x1.003 | x0.782 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 1.538 | 1.542 | x1.003 | level | 1 of 4 | - | - | x0.999 | x1.002 | x0.631 |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 1.173 | 1.182 | x1.008 | level | 2 of 4 | - | - | x0.999 | x0.998 | x0.926 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 0.854 | 0.862 | x1.009 | level | 2 of 4 | - | - | x0.998 | x1.001 | x0.742 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 0.962 | 0.964 | x1.002 | level | 2 of 4 | - | - | x0.993 | x1.002 | x0.897 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 0.627 | 0.626 | x0.999 | level | 2 of 4 | - | - | x1.001 | x1.001 | x1.699 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 0.518 | 0.512 | x0.988 | level | 3 of 4 | - | - | x1.000 | x1.001 | x1.339 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 0.472 | 0.468 | x0.992 | level | 3 of 4 | - | - | x1.000 | x1.001 | x1.280 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 0.588 | 0.579 | x0.986 | level | 3 of 4 | - | - | x1.001 | x1.001 | x2.246 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 0.295 | 0.294 | x0.997 | level | 2 of 4 | - | - | x1.006 | x1.001 | x3.255 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 0.276 | 0.272 | x0.986 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.822 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 0.156 | 0.154 | x0.985 | level | 4 of 4 | - | - | x0.999 | x1.000 | x1.292 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 0.108 | 0.106 | x0.981 | level | 4 of 4 | - | - | x0.996 | x1.000 | x0.966 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.0996 | 0.0982 | x0.986 | level | 4 of 4 | - | - | x0.989 | x1.000 | x0.167 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.0934 | 0.0936 | x1.002 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.219 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.0913 | 0.0916 | x1.003 | level | 1 of 4 | - | - | x0.984 | x1.000 | x0.467 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.0629 | 0.0637 | x1.013 | level | 3 of 4 | - | - | x0.997 | x0.995 | x1.031 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.0599 | 0.0609 | x1.017 | level | 1 of 4 | - | - | x1.003 | x1.005 | x0.995 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.0634 | 0.0688 | x1.084 | level | 2 of 4 | - | - | x1.075 | x0.911 | x1.001 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.0633 | 0.0702 | x1.109 | level | 2 of 4 | - | - | x1.110 | x0.952 | x0.997 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.0684 | 0.0681 | x0.995 | level | 3 of 4 | - | - | x0.996 | x0.996 | x0.981 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.0664 | 0.0661 | x0.997 | level | 3 of 4 | - | - | x0.996 | x0.985 | x0.978 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.0325 | 0.0323 | x0.992 | level | 3 of 4 | - | - | x0.992 | x0.994 | x1.005 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.0339 | 0.0341 | x1.007 | level | 0 of 4 | - | - | x1.007 | x1.006 | x0.991 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.0336 | 0.0338 | x1.006 | level | 1 of 4 | - | - | x1.004 | x1.005 | x1.001 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 208.153 | 211.877 | x1.018 | level | 0 of 4 | - | - | x1.004 | x1.012 | x0.676 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 106.375 | 106.346 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.893 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 92.841 | 92.841 | x1.000 | level | 1 of 4 | - | - | x1.002 | x1.000 | x2.195 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 55.329 | 56.050 | x1.013 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.237 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 51.056 | 51.288 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.494 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 33.682 | 33.882 | x1.006 | level | 2 of 4 | - | - | x1.007 | x1.000 | x2.466 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 32.154 | 31.086 | x0.967 | level | 3 of 4 | - | - | x0.991 | x1.000 | x0.623 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 18.324 | 18.619 | x1.016 | level | 0 of 4 | - | - | x1.004 | x1.000 | x0.446 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 16.859 | 17.234 | x1.022 | level | 0 of 4 | - | - | x1.016 | x1.000 | x4.602 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 13.142 | 13.420 | x1.021 | level | 1 of 4 | - | - | x1.020 | x1.000 | x1.902 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 11.456 | 11.329 | x0.989 | level | 3 of 4 | - | - | x1.010 | x1.000 | x1.784 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 10.710 | 10.516 | x0.982 | level | 4 of 4 | - | - | x0.989 | x1.000 | x0.178 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 9.303 | 9.336 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.339 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 8.695 | 8.731 | x1.004 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.957 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 8.300 | 8.388 | x1.011 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.572 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 8.086 | 8.093 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.820 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 8.004 | 8.002 | x1.000 | level | 1 of 4 | - | - | x1.005 | x1.000 | x0.923 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 8.030 | 7.889 | x0.982 | level | 4 of 4 | - | - | x0.991 | x1.000 | x0.899 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 3.748 | 3.558 | x0.949 | level | 4 of 4 | - | - | x0.937 | x0.973 | x0.998 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 3.485 | 3.502 | x1.005 | level | 2 of 4 | - | - | x1.006 | x0.980 | x1.005 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 2.922 | 2.857 | x0.978 | level | 3 of 4 | - | - | x0.982 | x1.026 | x0.990 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 3.054 | 2.863 | x0.937 | level | 2 of 4 | - | - | x0.937 | x1.012 | x0.978 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 4.130 | 4.102 | x0.993 | level | 2 of 4 | - | - | x0.993 | x0.991 | x1.001 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 4.180 | 4.149 | x0.992 | level | 4 of 4 | - | - | x0.992 | x1.000 | x0.981 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 3.062 | 3.085 | x1.007 | level | 2 of 4 | - | - | x1.000 | x1.008 | x1.159 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 2.115 | 2.130 | x1.007 | level | 0 of 4 | - | - | x1.004 | x1.006 | x0.765 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.696 | 1.703 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.004 | x1.141 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.464 | 1.466 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.003 | x0.968 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.351 | 1.350 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.002 | x0.597 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 1.019 | 1.015 | x0.997 | level | 3 of 4 | - | - | x1.000 | x0.998 | x1.148 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.732 | 0.732 | x0.999 | level | 4 of 4 | - | - | x0.998 | x1.001 | x0.920 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 0.820 | 0.814 | x0.993 | level | 4 of 4 | - | - | x0.996 | x1.002 | x0.610 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.524 | 0.527 | x1.005 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.511 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.426 | 0.427 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.001 | x3.349 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.390 | 0.392 | x1.004 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.837 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.482 | 0.487 | x1.009 | level | 1 of 4 | - | - | x1.002 | x1.002 | x1.236 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.242 | 0.241 | x0.997 | level | 3 of 4 | - | - | x0.998 | x1.001 | x0.882 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.224 | 0.224 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.907 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.126 | 0.126 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.001 | x4.972 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.0885 | 0.0880 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.754 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.0815 | 0.0810 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.935 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.0780 | 0.0778 | x0.998 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.560 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.0781 | 0.0772 | x0.988 | level | 4 of 4 | - | - | x0.990 | x1.000 | x0.555 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.0590 | 0.0594 | x1.008 | level | 2 of 4 | - | - | x1.013 | x1.033 | x1.024 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.0491 | 0.0487 | x0.993 | level | 2 of 4 | - | - | x0.992 | x1.018 | x1.000 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.0645 | 0.0708 | x1.098 | level | 2 of 4 | - | - | x1.096 | x0.898 | x1.007 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.0646 | 0.0720 | x1.115 | level | 2 of 4 | - | - | x1.118 | x0.951 | x1.001 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.0646 | 0.0620 | x0.959 | level | 3 of 4 | - | - | x0.957 | x1.001 | x0.978 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.0672 | 0.0671 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.982 | x0.988 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.0315 | 0.0314 | x0.996 | level | 1 of 4 | - | - | x0.995 | x0.993 | x1.002 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.0332 | 0.0332 | x1.002 | level | 1 of 4 | - | - | x1.000 | x0.998 | x1.003 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.0334 | 0.0332 | x0.995 | level | 2 of 4 | - | - | x0.994 | x0.991 | x1.001 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 206.077 | 208.368 | x1.011 | level | 0 of 4 | - | - | x1.000 | x1.012 | x0.832 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 105.237 | 106.059 | x1.008 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.824 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 91.070 | 91.350 | x1.003 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.089 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 53.698 | 53.589 | x0.998 | level | 3 of 4 | - | - | x1.003 | x1.000 | x0.174 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 46.205 | 46.267 | x1.001 | level | 3 of 4 | - | - | x1.002 | x1.000 | x0.540 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 28.542 | 29.039 | x1.017 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.869 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 25.887 | 25.884 | x1.000 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.243 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 14.854 | 14.986 | x1.009 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.067 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 13.805 | 13.840 | x1.003 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.492 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 10.785 | 10.628 | x0.985 | level | 1 of 4 | - | - | x1.007 | x1.000 | x0.716 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 9.158 | 9.207 | x1.005 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.193 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 8.530 | 8.498 | x0.996 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.472 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 7.455 | 7.475 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.918 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 7.077 | 7.110 | x1.005 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.656 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 6.788 | 6.791 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.810 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 6.657 | 6.666 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.988 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 6.664 | 6.642 | x0.997 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.755 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 6.725 | 6.698 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.844 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 3.294 | 3.215 | x0.976 | level | 2 of 4 | - | - | x0.958 | x0.964 | x1.018 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 2.930 | 2.787 | x0.951 | level | 4 of 4 | - | - | x0.938 | x0.980 | x0.998 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 2.653 | 2.620 | x0.988 | level | 3 of 4 | - | - | x0.982 | x1.014 | x1.001 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 3.094 | 2.764 | x0.893 | level | 2 of 4 | - | - | x0.893 | x1.022 | x0.958 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 4.192 | 4.173 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.001 | x0.994 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 4.200 | 4.208 | x1.002 | level | 3 of 4 | - | - | x1.002 | x0.997 | x1.004 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 0.450 | 0.398 | x0.883 | level | 4 of 4 | x0.819 | - | x0.883 | x0.962 | x1.104 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.238 | 0.220 | x0.922 | level | 3 of 4 | x0.873 | - | x0.918 | x0.962 | x1.209 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.122 | 0.116 | x0.957 | level | 4 of 4 | x0.943 | - | x0.957 | x0.963 | x1.067 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.0728 | 0.0625 | x0.859 | level | 4 of 4 | x0.867 | - | x0.878 | x0.965 | x1.167 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.0567 | 0.0518 | x0.913 | level | 3 of 4 | x0.869 | - | x0.906 | x0.971 | x1.124 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0438 | 0.0461 | x1.053 | level | 0 of 4 | x1.032 | - | x1.056 | x0.987 | x0.985 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0377 | 0.0383 | x1.014 | level | 2 of 4 | x0.785 | - | x1.007 | x1.016 | x1.006 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0346 | 0.0332 | x0.961 | level | 3 of 4 | x0.943 | - | x0.960 | x1.020 | x0.953 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0315 | 0.0328 | x1.041 | level | 2 of 4 | x1.021 | - | x1.040 | x1.018 | x0.993 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0298 | 0.0311 | x1.043 | level | 1 of 4 | x1.045 | - | x1.027 | x1.017 | x1.013 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0311 | 0.0313 | x1.008 | level | 2 of 4 | x1.025 | - | x1.008 | x1.017 | x1.002 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0311 | 0.0316 | x1.014 | level | 1 of 4 | x0.998 | - | x1.013 | x1.017 | x0.962 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.0341 | 0.0344 | x1.007 | level | 2 of 4 | x1.011 | - | x1.006 | x1.017 | x1.006 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 3.693 | 3.704 | x1.003 | level | 2 of 4 | x1.013 | - | x0.990 | x0.964 | x0.970 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 2.359 | 2.287 | x0.970 | level | 2 of 4 | x1.020 | - | x0.970 | x0.978 | x1.028 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 2.708 | 2.599 | x0.960 | level | 3 of 4 | x0.980 | - | x0.953 | x0.991 | x1.063 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 2.381 | 2.358 | x0.990 | level | 2 of 4 | x1.117 | - | x0.989 | x0.975 | x1.032 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 2.661 | 2.559 | x0.962 | level | 2 of 4 | x0.950 | - | x0.961 | x0.989 | x1.061 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 2.569 | 2.509 | x0.977 | level | 3 of 4 | x0.992 | - | x0.982 | x0.998 | x1.041 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 3.067 | 2.865 | x0.934 | level | 3 of 4 | x0.903 | - | x0.933 | x1.005 | x0.950 |
| blake3-servil-mt / solo / LentMessages / 64 B | 0.939 | 0.938 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.012 | x2.748 |
| blake3-servil-mt / solo / LentMessages / 128 B | 1.077 | 1.079 | x1.002 | level | 1 of 4 | x1.002 | - | x1.001 | x1.007 | x0.649 |
| blake3-servil-mt / solo / LentMessages / 256 B | 1.152 | 1.154 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.004 | x0.728 |
| blake3-servil-mt / solo / LentMessages / 512 B | 1.188 | 1.190 | x1.002 | level | 0 of 4 | x1.002 | - | x1.000 | x1.002 | x0.619 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 1.211 | 1.216 | x1.004 | level | 2 of 4 | x1.004 | - | x1.000 | x1.001 | x1.102 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.358 | 0.358 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.001 | x0.866 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.114 | 0.114 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.788 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.0811 | 0.0809 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x0.823 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.0759 | 0.0757 | x0.997 | level | 4 of 4 | x0.997 | - | x0.998 | x1.000 | x2.416 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.0456 | 0.0446 | x0.978 | level | 2 of 4 | x0.994 | - | x0.978 | x1.015 | x1.013 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.0400 | 0.0392 | x0.981 | level | 3 of 4 | x0.984 | - | x0.984 | x1.015 | x0.866 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.0341 | 0.0346 | x1.015 | level | 1 of 4 | x1.010 | - | x1.013 | x1.001 | x1.055 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.0338 | 0.0338 | x1.002 | level | 2 of 4 | x1.014 | - | x1.003 | x1.000 | x1.006 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.137 | 0.137 | x0.997 | level | 2 of 4 | x0.997 | - | x0.997 | x0.997 | x1.012 |
| blake3-servil-mt / solo / Collection / git objects | 0.00830 | 0.00824 | x0.993 | level | 3 of 4 | x0.993 | - | x0.989 | x0.974 | x1.010 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0112 | 0.0119 | x1.066 | level | 2 of 4 | x1.034 | - | x1.069 | x1.063 | x1.097 |
| blake3-servil-mt / solo / LentBatches / 16 | 7.581 | 7.663 | x1.011 | level | 0 of 4 | x1.011 | - | x1.012 | x0.998 | x1.552 |
| blake3-servil-mt / solo / LentBatches / 64 | 6.637 | 6.653 | x1.003 | level | 2 of 4 | x1.003 | - | x1.004 | x0.999 | x0.510 |
| blake3-servil-mt / solo / LentBatches / 256 | 6.646 | 6.576 | x0.990 | level | 3 of 4 | x0.990 | - | x0.989 | x0.999 | x19.830 |
| blake3-servil-mt / solo / LentBatches / 1024 | 7.038 | 7.055 | x1.002 | level | 2 of 4 | x1.002 | - | x0.999 | x1.000 | x1.697 |
| blake3-servil-mt / solo / LentBatches / 4096 | 6.834 | 6.835 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.001 |
| blake3-servil-mt / solo / LentBatches / 16384 | 3.154 | 3.217 | x1.020 | level | 0 of 4 | x1.067 | - | x1.021 | x1.009 | x1.003 |
| blake3-servil-mt / solo / LentBatches / 65536 | 2.869 | 2.970 | x1.035 | level | 1 of 4 | x1.111 | - | x1.036 | x1.002 | x0.969 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.0388 | 0.0394 | x1.015 | level | 2 of 4 | x1.000 | - | x1.015 | x1.004 | x1.003 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.0378 | 0.0413 | x1.093 | level | 1 of 4 | x0.966 | - | x1.094 | x1.001 | x0.928 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.124 | 0.127 | x1.029 | level | 1 of 4 | x1.029 | - | x1.002 | x1.001 | x13.977 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.0696 | 0.0709 | x1.018 | level | 1 of 4 | x1.068 | - | x1.018 | x1.007 | x0.998 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.0706 | 0.0755 | x1.070 | level | 1 of 4 | x1.213 | - | x1.069 | x0.995 | x1.055 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.0762 | 0.0775 | x1.017 | level | 2 of 4 | x1.042 | - | x1.017 | x0.990 | x1.028 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.0503 | 0.0484 | x0.963 | level | 3 of 4 | x0.930 | - | x0.963 | x1.016 | x0.897 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.0923 | 0.0909 | x0.985 | level | 3 of 4 | x0.966 | - | x0.985 | x1.005 | x0.831 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.0608 | 0.0612 | x1.006 | level | 1 of 4 | x0.985 | - | x1.006 | x1.012 | x1.010 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.132 | 0.133 | x1.009 | level | 2 of 4 | x1.008 | - | x1.008 | x0.994 | x1.017 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.0688 | 0.0746 | x1.085 | level | 1 of 4 | x1.294 | - | x1.066 | x0.983 | x1.035 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.0523 | 0.0536 | x1.026 | level | 1 of 4 | x1.015 | - | x1.026 | x1.033 | x0.843 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 0.298 | 0.293 | x0.983 | level | 3 of 4 | - | - | x0.976 | x0.928 | x1.017 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.153 | 0.145 | x0.950 | level | 3 of 4 | - | - | x0.950 | x0.974 | x1.077 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.192 | 0.182 | x0.949 | level | 3 of 4 | - | - | x0.965 | x0.938 | x1.030 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.149 | 0.141 | x0.951 | level | 3 of 4 | - | - | x0.951 | x0.979 | x0.866 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.225 | 0.226 | x1.005 | level | 3 of 4 | - | - | x0.941 | x0.918 | x1.014 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.139 | 0.137 | x0.986 | level | 3 of 4 | - | - | x0.986 | x0.985 | x0.976 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.0345 | 0.0341 | x0.988 | level | 2 of 4 | x0.975 | - | x0.989 | x1.012 | x0.995 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.0920 | 0.0920 | x1.000 | level | 2 of 4 | x0.996 | - | x1.003 | x1.014 | x0.979 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 4 of 4 | x1.178 | - | x0.958 | x1.016 | x0.928 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 7.441 | 7.530 | x1.012 | level | 2 of 4 | - | - | x0.979 | x1.002 | x1.073 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 1.877 | 1.862 | x0.992 | level | 1 of 4 | - | - | x0.988 | x1.001 | x1.057 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 0.637 | 0.643 | x1.009 | level | 2 of 4 | - | - | x0.998 | x0.998 | x1.021 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 0.947 | 0.947 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.003 | x0.152 |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 1.244 | 1.247 | x1.003 | level | 0 of 4 | x1.002 | - | x1.002 | x1.001 | x0.908 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.364 | 0.365 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.001 | x0.087 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 5.633 | 5.906 | x1.048 | level | 2 of 4 | x1.094 | - | x1.049 | x0.996 | x1.058 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.0934 | 0.0923 | x0.988 | level | 2 of 4 | x1.028 | - | x0.988 | x1.009 | x1.006 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0313 | 0.0297 | x0.951 | level | 4 of 4 | x1.011 | - | x0.969 | x1.017 | x0.999 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 0.370 | 0.363 | x0.980 | level | 3 of 4 | x0.929 | - | x0.983 | x0.955 | x1.224 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0348 | 0.0367 | x1.056 | level | 0 of 4 | x1.133 | - | x1.052 | x0.979 | x1.007 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00351 | 0.00344 | x0.979 | level | 4 of 4 | x0.960 | - | x0.974 | x1.029 | x1.010 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 0.418 | 0.446 | x1.068 | level | 1 of 4 | - | - | x1.066 | x0.962 | x0.934 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.218 | 0.215 | x0.986 | level | 2 of 4 | - | - | x0.986 | x0.962 | x1.026 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.123 | 0.124 | x1.006 | level | 2 of 4 | - | - | x1.005 | x0.963 | x0.968 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.0734 | 0.0769 | x1.049 | level | 1 of 4 | - | - | x1.041 | x0.965 | x0.993 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.0615 | 0.0626 | x1.017 | level | 1 of 4 | - | - | x1.023 | x0.970 | x1.017 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.0940 | 0.103 | x1.092 | level | 0 of 4 | - | - | x0.994 | x0.971 | x1.029 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.0453 | 0.0513 | x1.132 | level | 1 of 4 | - | - | x1.036 | x1.016 | x1.008 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0396 | 0.0398 | x1.005 | level | 2 of 4 | - | - | x1.001 | x1.020 | x1.019 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0375 | 0.0382 | x1.018 | level | 0 of 4 | - | - | x1.019 | x1.018 | x1.031 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0386 | 0.0387 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.017 | x0.994 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.0398 | 0.0400 | x1.006 | level | 2 of 4 | - | - | x1.004 | x1.018 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.0461 | 0.0477 | x1.037 | level | 1 of 4 | - | - | x1.055 | x1.015 | x0.974 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.0493 | 0.0530 | x1.075 | level | 1 of 4 | - | - | x1.079 | x1.017 | x0.965 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 4.216 | 4.451 | x1.056 | level | 0 of 4 | - | - | x1.052 | x0.964 | x1.132 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 3.099 | 3.133 | x1.011 | level | 2 of 4 | - | - | x1.001 | x0.977 | x1.021 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 3.106 | 3.117 | x1.004 | level | 2 of 4 | - | - | x1.000 | x0.992 | x0.997 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 2.920 | 2.894 | x0.991 | level | 4 of 4 | - | - | x0.988 | x0.977 | x1.022 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 3.338 | 3.489 | x1.045 | level | 1 of 4 | - | - | x1.023 | x0.977 | x0.978 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 2.886 | 3.071 | x1.064 | level | 1 of 4 | - | - | x1.068 | x1.017 | x0.985 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 3.260 | 3.255 | x0.998 | level | 2 of 4 | - | - | x0.990 | x1.063 | x0.879 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 0.940 | 0.940 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.012 | x1.059 |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 1.078 | 1.079 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.007 | x1.021 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 1.151 | 1.153 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.004 | x1.231 |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 1.188 | 1.189 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.002 | x0.909 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 1.212 | 1.212 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.001 | x1.068 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.358 | 0.358 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.023 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.114 | 0.114 | x0.996 | level | 4 of 4 | - | - | x0.996 | x1.000 | x1.010 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.0813 | 0.0810 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.822 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.0762 | 0.0761 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.735 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.0569 | 0.0562 | x0.988 | level | 2 of 4 | - | - | x0.986 | x1.016 | x0.990 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.0434 | 0.0435 | x1.002 | level | 1 of 4 | - | - | x1.003 | x1.017 | x0.933 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.0562 | 0.0583 | x1.038 | level | 0 of 4 | - | - | x1.031 | x1.075 | x0.917 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.0503 | 0.0513 | x1.019 | level | 1 of 4 | - | - | x1.012 | x1.020 | x1.021 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.137 | 0.136 | x0.993 | level | 4 of 4 | - | - | x0.993 | x0.996 | x0.998 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0159 | 0.0163 | x1.025 | level | 0 of 4 | - | - | x0.926 | x0.931 | x0.950 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0179 | 0.0180 | x1.007 | level | 1 of 4 | - | - | x0.985 | x0.979 | x0.968 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 7.546 | 7.599 | x1.007 | level | 0 of 4 | - | - | x1.007 | x0.998 | x0.862 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 6.652 | 6.651 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.999 | x0.904 |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 6.580 | 6.563 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x1.042 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 7.031 | 7.041 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.697 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 6.846 | 6.806 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.667 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 3.716 | 3.757 | x1.011 | level | 2 of 4 | - | - | x1.013 | x1.030 | x1.001 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 3.464 | 3.230 | x0.933 | level | 2 of 4 | - | - | x0.933 | x1.049 | x0.896 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.0589 | 0.0594 | x1.009 | level | 1 of 4 | - | - | x1.005 | x1.005 | x1.008 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.0578 | 0.0580 | x1.004 | level | 2 of 4 | - | - | x0.999 | x1.002 | x1.003 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.124 | 0.124 | x1.001 | level | 2 of 4 | - | - | x1.000 | x1.001 | x1.083 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.0787 | 0.0783 | x0.995 | level | 3 of 4 | - | - | x0.998 | x1.012 | x1.005 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.0992 | 0.100 | x1.013 | level | 3 of 4 | - | - | x1.013 | x0.990 | x0.992 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.122 | 0.123 | x1.006 | level | 2 of 4 | - | - | x1.006 | x0.973 | x1.017 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.0690 | 0.0695 | x1.008 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.029 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.180 | 0.179 | x0.994 | level | 3 of 4 | - | - | x0.994 | x0.963 | x1.016 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.0810 | 0.0820 | x1.013 | level | 1 of 4 | - | - | x1.015 | x0.998 | x0.989 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.185 | 0.184 | x0.995 | level | 2 of 4 | - | - | x0.999 | x0.980 | x0.964 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.107 | 0.112 | x1.047 | level | 2 of 4 | - | - | x1.050 | x1.036 | x1.088 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.0682 | 0.0669 | x0.981 | level | 4 of 4 | - | - | x0.979 | x0.973 | x1.014 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.0469 | 0.0487 | x1.037 | level | 1 of 4 | - | - | x1.034 | x1.012 | x0.982 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.0921 | 0.0921 | x1.000 | level | 3 of 4 | - | - | x0.948 | x1.015 | x1.045 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 4 of 4 | - | - | x0.893 | x1.002 | x0.767 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 0.947 | 0.947 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.003 | x0.916 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 1.244 | 1.246 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.001 | x1.202 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.364 | 0.365 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.001 | x0.969 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 17.162 | 17.913 | x1.044 | level | 1 of 4 | - | - | x1.023 | x0.991 | x1.038 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.293 | 0.331 | x1.131 | level | 0 of 4 | - | - | x0.987 | x1.005 | x0.994 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0395 | 0.0394 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.017 | x0.989 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 0.356 | 0.366 | x1.029 | level | 1 of 4 | - | - | x1.028 | x0.955 | x0.983 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0759 | 0.0802 | x1.057 | level | 2 of 4 | - | - | x0.994 | x0.979 | x0.979 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.00656 | 0.00671 | x1.022 | level | 2 of 4 | - | - | x0.994 | x1.017 | x1.048 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 B | 0.893 | 0.584 | x0.653 | level | 4 of 4 | - | - | x0.654 | x0.962 | x0.982 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 128 B | 0.459 | 0.324 | x0.706 | level | 4 of 4 | - | - | x0.706 | x0.962 | x0.990 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 B | 0.267 | 0.208 | x0.781 | level | 4 of 4 | - | - | x0.781 | x0.963 | x0.870 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 512 B | 0.157 | 0.124 | x0.792 | level | 3 of 4 | - | - | x0.792 | x0.965 | x0.942 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 KiB | 0.129 | 0.0944 | x0.730 | level | 4 of 4 | - | - | x0.730 | x0.971 | x0.917 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 KiB | 0.0943 | 0.0845 | x0.896 | level | 4 of 4 | - | - | x0.903 | x0.985 | x1.003 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 KiB | 0.0835 | 0.0730 | x0.875 | level | 3 of 4 | - | - | x0.874 | x1.017 | x0.995 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 KiB | 0.0812 | 0.0641 | x0.790 | level | 4 of 4 | - | - | x0.797 | x1.021 | x0.999 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 KiB | 0.0767 | 0.0634 | x0.826 | level | 4 of 4 | - | - | x0.826 | x1.020 | x1.006 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 MiB | 0.0776 | 0.0590 | x0.760 | level | 4 of 4 | - | - | x0.764 | x1.020 | x0.991 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 MiB | 0.0748 | 0.0549 | x0.734 | level | 4 of 4 | - | - | x0.742 | x1.018 | x0.993 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 MiB | 0.0733 | 0.0543 | x0.740 | level | 4 of 4 | - | - | x0.745 | x1.019 | x0.997 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 MiB | 0.0753 | 0.0615 | x0.817 | level | 4 of 4 | - | - | x0.815 | x1.019 | x1.016 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16 | 9.479 | 8.003 | x0.844 | level | 4 of 4 | - | - | x0.841 | x0.964 | x1.015 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 64 | 6.845 | 5.867 | x0.857 | level | 4 of 4 | - | - | x0.856 | x0.977 | x1.014 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 256 | 7.226 | 5.764 | x0.798 | level | 4 of 4 | - | - | x0.799 | x0.992 | x0.995 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 1024 | 5.670 | 4.648 | x0.820 | level | 4 of 4 | - | - | x0.820 | x0.979 | x1.006 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 4096 | 5.379 | 5.302 | x0.986 | level | 2 of 4 | - | - | x0.986 | x0.990 | x0.993 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16384 | 4.430 | 4.478 | x1.011 | level | 1 of 4 | - | - | x1.011 | x0.982 | x0.985 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 65536 | 3.207 | 3.222 | x1.005 | level | 2 of 4 | - | - | x1.004 | x0.998 | x0.989 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 B | 0.939 | 0.939 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.012 | x0.923 |
| blake3-servil-mt / shared-two-caches / LentMessages / 128 B | 1.077 | 1.079 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.007 | x1.026 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 B | 1.151 | 1.153 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.004 | x0.818 |
| blake3-servil-mt / shared-two-caches / LentMessages / 512 B | 1.188 | 1.189 | x1.001 | level | 0 of 4 | - | - | x1.000 | x1.002 | x0.970 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 KiB | 1.212 | 1.212 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.001 | x0.991 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 KiB | 0.358 | 0.357 | x0.999 | level | 4 of 4 | - | - | x0.999 | x1.000 | x1.169 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 KiB | 0.114 | 0.114 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.000 | x1.168 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 KiB | 0.0811 | 0.0808 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.957 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 KiB | 0.0775 | 0.0771 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.793 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 MiB | 0.0645 | 0.0648 | x1.006 | level | 1 of 4 | - | - | x1.004 | x1.013 | x1.000 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 MiB | 0.0436 | 0.0421 | x0.965 | level | 2 of 4 | - | - | x0.962 | x1.015 | x1.025 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 MiB | 0.0402 | 0.0402 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.009 | x1.001 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 MiB | 0.0372 | 0.0371 | x0.999 | level | 3 of 4 | - | - | x0.999 | x0.997 | x1.005 |
| blake3-servil-mt / shared-two-caches / Interleaved / 256 | 0.137 | 0.136 | x0.995 | level | 3 of 4 | - | - | x0.995 | x0.997 | x1.002 |
| blake3-servil-mt / shared-two-caches / Collection / git objects | 0.0158 | 0.0155 | x0.980 | level | 3 of 4 | - | - | x0.989 | x0.991 | x1.015 |
| blake3-servil-mt / shared-two-caches / Collection / Nix files | 0.0175 | 0.0176 | x1.005 | level | 2 of 4 | - | - | x1.003 | x1.004 | x1.015 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16 | 7.542 | 7.590 | x1.006 | level | 0 of 4 | - | - | x1.006 | x0.998 | x0.861 |
| blake3-servil-mt / shared-two-caches / LentBatches / 64 | 6.629 | 6.638 | x1.001 | level | 1 of 4 | - | - | x1.001 | x0.999 | x0.989 |
| blake3-servil-mt / shared-two-caches / LentBatches / 256 | 6.573 | 6.557 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.400 |
| blake3-servil-mt / shared-two-caches / LentBatches / 1024 | 7.016 | 7.027 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.128 |
| blake3-servil-mt / shared-two-caches / LentBatches / 4096 | 6.963 | 6.946 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.775 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16384 | 4.331 | 4.322 | x0.998 | level | 1 of 4 | - | - | x0.997 | x1.006 | x1.000 |
| blake3-servil-mt / shared-two-caches / LentBatches / 65536 | 3.041 | 3.070 | x1.010 | level | 1 of 4 | - | - | x1.008 | x0.996 | x0.994 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / git objects | 0.0723 | 0.0706 | x0.976 | level | 3 of 4 | - | - | x0.968 | x1.005 | x0.976 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / Nix files | 0.0714 | 0.0670 | x0.939 | level | 3 of 4 | - | - | x0.940 | x1.002 | x0.994 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1024 | 0.126 | 0.126 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.001 | x1.065 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 4096 | 0.0738 | 0.0744 | x1.008 | level | 1 of 4 | - | - | x1.005 | x0.998 | x1.017 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 16384 | 0.0799 | 0.0863 | x1.081 | level | 2 of 4 | - | - | x1.082 | x0.995 | x1.016 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 | 0.0838 | 0.0828 | x0.988 | level | 2 of 4 | - | - | x0.989 | x0.993 | x0.986 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 262144 | 0.0581 | 0.0591 | x1.017 | level | 1 of 4 | - | - | x1.017 | x1.036 | x0.991 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 32 B | 0.177 | 0.171 | x0.965 | level | 3 of 4 | - | - | x0.966 | x1.007 | x0.989 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 32 B | 0.0804 | 0.0813 | x1.012 | level | 2 of 4 | - | - | x1.014 | x0.982 | x1.104 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 16 B | 0.160 | 0.159 | x0.994 | level | 2 of 4 | - | - | x1.005 | x0.980 | x1.008 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 48 B | 0.121 | 0.130 | x1.069 | level | 2 of 4 | - | - | x1.070 | x0.931 | x1.096 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 48 B | 0.0650 | 0.0640 | x0.985 | level | 3 of 4 | - | - | x0.983 | x0.991 | x0.892 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / saturated | 0.0798 | 0.0618 | x0.773 | level | 4 of 4 | - | - | x0.775 | x1.018 | x1.008 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 2 μs | 0.102 | 0.0922 | x0.903 | faster | 4 of 4 | - | - | x0.878 | x1.012 | x1.032 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 3 of 4 | - | - | x0.789 | x1.001 | x0.970 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 64 B | 0.946 | 0.946 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.003 | x1.020 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 1 KiB | 1.245 | 1.246 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.001 | x1.098 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 4 KiB | 0.364 | 0.365 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.001 | x0.992 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 64 B | 17.401 | 17.263 | x0.992 | level | 3 of 4 | - | - | x0.927 | x1.011 | x1.022 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 4 KiB | 0.285 | 0.292 | x1.026 | level | 2 of 4 | - | - | x0.994 | x1.010 | x1.005 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 1 MiB | 0.0836 | 0.0577 | x0.690 | level | 4 of 4 | - | - | x0.702 | x1.021 | x0.992 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 64 B | 0.415 | 0.424 | x1.022 | level | 1 of 4 | - | - | x1.022 | x0.955 | x1.011 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 4 KiB | 0.0649 | 0.0655 | x1.010 | level | 2 of 4 | - | - | x0.962 | x0.984 | x0.972 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 1 MiB | 0.00660 | 0.00660 | x1.000 | level | 2 of 4 | - | - | x1.021 | x1.041 | x1.047 |
