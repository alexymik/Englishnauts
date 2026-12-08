#!/bin/sh
# Send commands to the running np2trace debugger and print the reply.
# Usage: tools/dbg.sh 'regs' 'peek ds:5753 2' ...   or   echo 'regs' | tools/dbg.sh
# Commands: regs | peek ADDR [LEN] | poke ADDR HEX | find HEX | patch FIND | REPL
#           autopatch FIND | REPL | unpatch | dump FILE ADDR LEN | trace HEX [STEPS] | untrace
# ADDR: ds:1234, cs:1234, es:, ss:, 1A66:1234, L12345. Hex may contain spaces and ?? wildcards.
D="${NP2TRACE_OUT:-$(cd "$(dirname "$0")/.." && pwd)/trace/live}"
[ -d "$D" ] || { echo "no debugger dir $D (start play/debug.sh)"; exit 1; }
OUT="$D/out.txt"; touch "$OUT"; START=$(wc -c < "$OUT")
TMP="$D/cmd.tmp"
if [ $# -gt 0 ]; then printf '%s\n' "$@" > "$TMP"; else cat > "$TMP"; fi
mv "$TMP" "$D/cmd.txt"
i=0
while [ $i -lt 100 ]; do
  if tail -c +$((START+1)) "$OUT" | grep -q '^# done'; then
    tail -c +$((START+1)) "$OUT" | sed '/^# done$/d'; exit 0
  fi
  sleep 0.1; i=$((i+1))
done
echo "no reply after 10s (is the emulator running and not paused?)"; exit 1
