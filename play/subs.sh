#!/bin/sh
# Policenauts with voice+text subtitles (custom core). Debugger dir: trace/live (tools/dbg.sh).
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
"$HERE/mkdisks.sh"
mkdir -p "$ROOT/trace/live"
export NP2TRACE_OUT="$ROOT/trace/live" NP2_SUBS=1
exec /Applications/RetroArch.app/Contents/MacOS/RetroArch \
  --appendconfig "$HERE/window-1x.cfg|$HERE/bg.cfg" \
  -L "$ROOT/src/NP2kai/sdl/np2kai_libretro.dylib" "${1:-$HERE/Policenauts.cmd}"
