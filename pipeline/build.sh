#!/bin/sh
# All mountains at once: sh pipeline/build.sh [serra canyon crista]   (maps to look at: build/<name>.png)
cd "$(dirname "$0")/.."; mkdir -p build; B=/Applications/Blender.app/Contents/MacOS/Blender
# one after the other: each needs some 2 GB
for k in ${*:-serra canyon crista}; do (OMP_NUM_THREADS=2 $B -b --factory-startup --python-exit-code 1 --python pipeline/world.py -- $k > build/$k.log 2>&1 || tail -5 build/$k.log; ffmpeg -v error -y -i public/assets/$k/map.ppm build/$k.png; rm -f public/assets/$k/map.ppm; $B -b --factory-startup --python-exit-code 1 --python pipeline/props.py -- $k >> build/$k.log 2>&1 || tail -5 build/$k.log); done
