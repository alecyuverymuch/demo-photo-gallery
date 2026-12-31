#!/bin/sh
# full.sh: the race at full size, six frames per start; finished frames are skipped, so it can be stopped and restarted
cd "$(dirname "$0")"; s=$(date +%s); n=0
while [ $n -lt 14 ]; do
 F=$(for i in $(seq 0 47); do [ -s full/r_$(printf %03d $i).jpg ] || printf "$i,"; done | cut -d, -f1-6 | sed 's/,$//'); [ -z "$F" ] && break
 sh r.sh log_full.txt mode=seq out=full/r frames=$F w=1920 spp=64; n=$((n+1)); sleep 3; done
echo "race $(ls full/r_*.jpg | wc -l) frames $(( $(date +%s)-s ))s"
