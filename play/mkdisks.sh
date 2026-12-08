#!/bin/sh
# Write the RetroArch disk files (.cmd / .m3u) with absolute paths for this checkout.
# Expects play/BOOT.hdm (built by tools/make_bootdisk.sh) and the game CD image in game/.
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
CUE="$ROOT/game/Policenauts (merged).cue"
for d in BOOT:Policenauts DEBUG:Debug TEST:Test; do
  img="${d%%:*}"; name="${d##*:}"
  printf 'np2kai "%s" "%s"\n' "$HERE/$img.hdm" "$CUE" > "$HERE/$name.cmd"
done
printf '%s\n%s\n' "$HERE/BOOT.hdm" "$ROOT/game/Policenauts.cue" > "$HERE/Policenauts.m3u"
printf '%s\n%s\n' "$HERE/DEBUG.hdm" "$ROOT/game/Policenauts.cue" > "$HERE/Debug.m3u"
