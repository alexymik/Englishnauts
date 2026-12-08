#!/bin/sh
# Launch Policenauts on the custom np2kai core with the np2trace debugger enabled.
# Usage: play/debug.sh [disk.cmd]   (default: play/Policenauts.cmd)
# Debugger directory: trace/live  (send commands with tools/dbg.sh)
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
"$HERE/mkdisks.sh"
DISK="${1:-$HERE/Policenauts.cmd}"
mkdir -p "$ROOT/trace/live"
export NP2TRACE_OUT="$ROOT/trace/live"
export NP2_SUBS=1
exec /Applications/RetroArch.app/Contents/MacOS/RetroArch \
  --appendconfig "$HERE/window-1x.cfg" \
  -L "$ROOT/src/NP2kai/sdl/np2kai_libretro.dylib" "$DISK"
