#!/bin/sh
# 用法: ./shot.sh <输出png> <url> [宽] [高] [等待ms]
OUT="$1"; URL="$2"; W="${3:-1280}"; H="${4:-800}"; T="${5:-6000}"
PROF="/tmp/edge_shot_$$"
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
  --headless=new --disable-gpu --enable-unsafe-swiftshader \
  --user-data-dir="$PROF" --no-first-run --no-default-browser-check --disable-extensions \
  --hide-scrollbars --enable-logging=stderr --v=0 \
  --window-size=$W,$H --virtual-time-budget=$T \
  --screenshot="$OUT" "$URL" 2>&1 | grep -iE "CONSOLE|Uncaught" | grep -v "ProtocolLaunch" | head -12
rm -rf "$PROF"
