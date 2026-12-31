#!/bin/sh
# figs.sh: every guest through the whole jump, two at a time (no graphics chip needed)
cd "$(dirname "$0")"; export SEQ=$(python3 -c "import json;print(','.join(map(str,json.load(open('timing.json'))['times'])))"); s=$(date +%s)
b(){ for i in "$@"; do ./b.sh person.py $i > log/s$i.txt 2>&1; done; }
b 3 6 4 0 & b 1 7 5 2 & wait
for i in 0 1 2 3 4 5 6 7; do echo "$i saved $(grep -c saved log/s$i.txt) $(grep -E 'Error|line [0-9]' log/s$i.txt | tail -2)"; done; echo "$(( $(date +%s)-s ))s"; ls figs/seq | wc -l
