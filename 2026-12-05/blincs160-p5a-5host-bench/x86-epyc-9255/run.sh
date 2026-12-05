#!/bin/sh
set -eu
uname -a
lscpu | grep -E "Model name|Architecture|CPU\(s\):|Flags" | head -n 6 || true
rm -rf src-signet
git clone --depth 5 --branch blincs160-pid5a https://github.com/devonjonte/signet.git src-signet
cd src-signet
git rev-parse HEAD
cargo build --release --manifest-path bench/Cargo.toml
echo "=== RUN 1 ==="
./bench/target/release/signet-bench
echo "=== RUN 2 ==="
./bench/target/release/signet-bench
echo "=== RUN 3 ==="
./bench/target/release/signet-bench
