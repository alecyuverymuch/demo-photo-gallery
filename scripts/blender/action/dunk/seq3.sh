#!/bin/sh
# seq3.sh <folder> <width> <samples>: all 48 frames, 8 per Blender start; finished frames are skipped, so it can be stopped and restarted
cd "$(dirname "$0")"; export SEQOUT=$1; k=0; s=$(date +%s)
while [ $(ls $1/r_*.png 2>/dev/null | wc -l) -lt 48 ] && [ $k -lt 9 ]; do ../gpu.sh ./b.sh shot2.py seq $2 $3 8 | grep -iE "error|Trace"; k=$((k+1)); sleep 3; done
echo "$1 $(ls $1/r_*.png | wc -l) frames $(( $(date +%s)-s ))s"
