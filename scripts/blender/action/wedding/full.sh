#!/bin/sh
# full.sh: the wedding at full size, 6 frames per start; finished frames are skipped, so it can be stopped and restarted
cd "$(dirname "$0")"; export EXPO=-0.25; s=$(date +%s); n=0
while [ $(ls full/r_*.png 2>/dev/null | wc -l) -lt 48 ] && [ $n -lt 14 ]; do ../gpu.sh ./b.sh still.py 1920 64 seq:full:6 > log/full.txt 2>&1; grep -E "Error|line [0-9]" log/full.txt; n=$((n+1)); sleep 3; done
for f in full/r_*.png; do python3 finish.py $f ${f%.png}.jpg; done; echo "wedding $(ls full/r_*.jpg | wc -l) frames $(( $(date +%s)-s ))s"
