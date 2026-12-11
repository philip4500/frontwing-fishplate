#!/bin/sh
# Double-click to open the fishplate showcase in your browser.
cd "$(dirname "$0")"
(sleep 1; open "http://localhost:8765/index.html") &
exec python3 -m http.server 8765 --bind 127.0.0.1
