#!/bin/sh
# Double-click in Finder to play: starts the local server if needed and opens the game.
# Closing this Terminal window stops the server it started.
cd "$(dirname "$0")/.." || exit 1
url=http://localhost:8765/
running() { curl --noproxy '*' -fs -m 2 "$url" | grep -q openkknd.js; }

if [ ! -f build-mac/openkknd.wasm ]; then
    echo "The game is not built yet, see mac/README.md"
    exit 1
fi
if running; then
    open "$url"
    exit 0
fi
python3 mac/serve.py 8765 &
server=$!
trap 'kill $server 2>/dev/null' EXIT
trap 'exit 0' HUP INT TERM
tries=0
until running; do
    tries=$((tries + 1))
    if [ $tries -ge 50 ] || ! kill -0 $server 2>/dev/null; then
        echo "The server did not start, is port 8765 used by another program?"
        exit 1
    fi
    sleep 0.2
done
open "$url"
echo "Keep this window open while playing."
wait $server
