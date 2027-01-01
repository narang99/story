#!/bin/bash
# Real-browser screenshot of a page, with its formulas. Usage: shot_page.sh <folder under papers/ or file path> <'#all' or '#step=N'> <out.png> [height]
# Also prints the title: with #all it says how many formulas KaTeX could not read.
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; D=$(mktemp -d)
case "$1" in /*) U="file://$1$2";; *) U="http://127.0.0.1:8765/$1/page/index.html$2";; esac
run(){ "$C" --headless=new --disable-gpu --user-data-dir="$D/$1" --hide-scrollbars --virtual-time-budget=8000 "${@:2}" & p=$!; for i in $(seq 30); do sleep 1; kill -0 $p 2>/dev/null || break; [ "$i" = 30 ] && kill $p; done; }
run a --window-size=1280,"${4:-1000}" --screenshot="$3" "$U" >/dev/null 2>&1
run b --dump-dom "$U" 2>/dev/null | grep -o '<title>[^<]*</title>'
rm -rf "$D"; ls -la "$3"
