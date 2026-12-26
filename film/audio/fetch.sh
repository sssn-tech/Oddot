#!/usr/bin/env bash
# Re-download the score if audio/src/kv-arena.mp3 is missing. "Arena" by KV, CC BY 4.0.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p src
curl -sSL -A "Mozilla/5.0" -e "https://www.free-stock-music.com/kv-arena.html" \
  -o src/kv-arena.mp3 "https://www.free-stock-music.com/music/kv/mp3/kv-arena.mp3"
echo "expected sha256: 6e446a2db1999e27a2fcf75e5cb7bf536e16de23fd9aaaf8de1fc9768ccee0f6"
sha256sum src/kv-arena.mp3
