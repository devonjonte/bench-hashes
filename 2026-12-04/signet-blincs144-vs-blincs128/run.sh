#!/bin/sh
set -eu
export PATH="$HOME/.cargo/bin:$PATH"

echo "=== HOST INFO ==="
uname -a
lscpu 2>/dev/null | grep -E 'Model name|Architecture|CPU\(s\):|Flags' | head -n 6 || true
rustc --version

WORK="$PWD/saved/src"
rm -rf "$WORK"
mkdir -p "$WORK"

git clone --quiet https://github.com/devonjonte/signet.git "$WORK/signet"

echo ""
echo "=== [1/3] BLINCS-144 (PID = 0x57, blincs144-pid57 @ e2c494f9865b, blake3-servil-core 0.14.0) ==="
git -C "$WORK/signet" checkout --quiet e2c494f9865b2ca4a6356c67751a06d028524d1f
git -C "$WORK/signet" rev-parse HEAD
cargo build --manifest-path "$WORK/signet/bench/Cargo.toml" --release --locked --quiet
"$WORK/signet/bench/target/release/signet-bench"

echo ""
echo "=== [2/3] BLINCS-128 (PID = 0x56, blincs-q40-pid56 @ f49f09ca4729, blake3-servil-core 0.13.0) ==="
git -C "$WORK/signet" checkout --quiet f49f09ca472912c8091516c16324dfba59405112
git -C "$WORK/signet" rev-parse HEAD
cargo build --manifest-path "$WORK/signet/bench/Cargo.toml" --release --locked --quiet
"$WORK/signet/bench/target/release/signet-bench"

echo ""
echo "=== [3/3] BLINCS-128 (PID = 0x56, blincs-q40-pid56 @ f49f09ca4729 + blake3-servil-core 0.14.0) ==="
sed -i 's/blake3-servil-core = "=0.13.0"/blake3-servil-core = "=0.14.0"/' "$WORK/signet/Cargo.toml"
cargo update --manifest-path "$WORK/signet/bench/Cargo.toml" -p blake3-servil-core --quiet
grep -A2 'name = "blake3-servil-core"' "$WORK/signet/bench/Cargo.lock" | head -n 3
cargo build --manifest-path "$WORK/signet/bench/Cargo.toml" --release --quiet
"$WORK/signet/bench/target/release/signet-bench"

rm -rf "$WORK"
echo ""
echo "=== DONE ==="
