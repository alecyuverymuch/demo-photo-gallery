#!/bin/sh
# r.sh <log> <scene args...>: one Cycles job through the shared GPU queue
l=$1; shift; ../gpu.sh /Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 --python scene.py -- eng=C "$@" > $l 2>&1 </dev/null; echo "exit $?"; grep -A12 Traceback $l; grep -E '^TIME' $l
