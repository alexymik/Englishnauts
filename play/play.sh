#!/bin/sh
# Launch Policenauts in a 1:1 (640x400) window. Pass "debug" to boot the diagnostic disk.
HERE="$(cd "$(dirname "$0")" && pwd)"
"$HERE/mkdisks.sh"
DISK="$HERE/Policenauts.cmd"; [ "$1" = debug ] && DISK="$HERE/Debug.cmd"
exec /Applications/RetroArch.app/Contents/MacOS/RetroArch \
  --appendconfig "$HERE/window-1x.cfg" \
  -L "$HOME/Library/Application Support/RetroArch/cores/np2kai_libretro.dylib" "$DISK"
