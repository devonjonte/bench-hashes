#!/bin/sh
# assemble.sh DEST_DIR LIBRARY_DIR B3SUM_DIR CROWD_DIR
# One machine's published record from its three runs: the library run's
# chart, report and samples, the b3sum run's, the crowd run's samples; the
# Mac runner's home as <runner-home>; the map redrawn from the folder by
# `bench-hashes map`; both digest lists rewritten. Run from the repository.
set -eu
dest=$1; lib=$2; b3=$3; crowd=$4
exe=$(pwd)/target/debug/bench-hashes
for f in bench-hashes.chart.svg bench-hashes.result.txt bench-hashes.samples.tsv; do cp "$lib/$f" "$dest/$f"; done
for f in b3sum.chart.svg b3sum.result.txt b3sum.samples.tsv; do cp "$b3/$f" "$dest/$f"; done
cp "$crowd/crowd.samples.tsv" "$dest/crowd.samples.tsv"
for f in "$dest"/*.tsv "$dest"/*.txt "$dest"/*.svg; do
  if grep -q '/Users/benchrunner' "$f"; then sed -i 's|/Users/benchrunner|<runner-home>|g' "$f"; fi
done
"$exe" map "$dest" > /dev/null
! grep -l '/Users/benchrunner' "$dest"/* || { echo "runner home left in $dest" >&2; exit 1; }
(cd "$dest" && files=$(ls | grep -v -x -e SHA256SUMS -e BLAKE3SUMS | LC_ALL=en_US.UTF-8 sort -f) && sha256sum $files > SHA256SUMS && b3sum $files > BLAKE3SUMS && sha256sum -c --quiet SHA256SUMS && b3sum -c --quiet BLAKE3SUMS)
echo "assembled $dest"
