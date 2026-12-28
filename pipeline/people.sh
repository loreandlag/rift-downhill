# The eight spectators, three at a time, then all into one file: sh pipeline/people.sh
cd "$(dirname "$0")/.." && mkdir -p build/people public/assets/crowd; B="/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python pipeline/people.py --"
for l in "0 1 2" "3 4 5" "6 7"; do for n in $l; do $B $n > build/people/$n.log 2>&1 & done; wait; done; $B join | grep crowd
