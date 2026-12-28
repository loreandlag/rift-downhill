#!/bin/sh
# Twigs and leaves as pictures (four together), then the trees made of them: sh pipeline/plants.sh
cd "$(dirname "$0")/.."; mkdir -p build; B=/Applications/Blender.app/Contents/MacOS/Blender
for c in 0 1 3 13; do $B -b --factory-startup --python-exit-code 1 --python pipeline/twigs.py -- cell=$c > build/twig_$c.log 2>&1 & done; wait
$B -b --factory-startup --python-exit-code 1 --python pipeline/trees.py > build/trees.log 2>&1 || tail -5 build/trees.log
