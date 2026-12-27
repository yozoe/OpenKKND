#!/bin/zsh
# Makes all maps in LIBRARY of reuse_map.py that have no pack yet, one after the other. A landscape stops at the first map that fails.
cd "$(dirname "$0")/../.."
PY=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
for landscape in canyon ruins meadow; do
  for name in $($PY -B -c "import sys; sys.path.insert(0, 'art/prototype'); import reuse_map; print(*reuse_map.LIBRARY['$landscape'])"); do
    [ -f bin/HD/$name.hdm ] && continue
    for attempt in 1 2 3; do
      echo "$(date +%H:%M) $name, attempt $attempt"
      $PY -B art/prototype/reuse_map.py make $name && break
    done
    [ -f bin/HD/$name.hdm ] || { echo "$name failed"; break }
  done
done
