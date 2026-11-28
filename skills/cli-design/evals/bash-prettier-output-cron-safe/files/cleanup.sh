#!/usr/bin/env bash
# Remove *.tmp files older than N days from a directory.
dir="$1"; days="${2:-7}"
if [ -z "$dir" ]; then echo "usage: cleanup.sh DIR [DAYS]"; exit 2; fi
if [ ! -d "$dir" ]; then echo "no such dir: $dir"; exit 1; fi
echo "scanning $dir"
n=0
for f in $(find "$dir" -name '*.tmp' -mtime +"$days"); do
  rm -f "$f"
  echo "removed $f"
  n=$((n+1))
done
echo "total: $n"
