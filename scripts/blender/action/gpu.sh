#!/bin/sh
# gpu.sh <command...>: waits its turn, so only one Cycles render uses the GPU at a time
L=$(cd "$(dirname "$0")"; pwd)/.gpu
until mkdir "$L" 2>/dev/null; do p=$(cat "$L/pid" 2>/dev/null); if [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null; then rm -f "$L/pid"; rmdir "$L"; else sleep 2; fi; done
echo $$ > "$L/pid"; trap 'rm -f "$L/pid"; rmdir "$L"' EXIT INT TERM; "$@"
