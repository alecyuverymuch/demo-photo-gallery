#!/bin/sh
# runs a script in the separate Blender profile
D=$(cd "$(dirname "$0")"; pwd); export BLENDER_USER_RESOURCES=$D/blender_profile
s=$1; shift; /Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 -P "$D/$s" -- "$@" 2>&1 | grep -vE "^\[INFO|Saved|Time:|^Fra:|^$|Blender quit"
