#!/bin/bash
# Build a bootable Policenauts system disk (play/BOOT.hdm) from:
#   $1 = a bootable NEC PC-98 MS-DOS floppy image (.d88 / .hdm / .fdi) - provides IO.SYS, MSDOS.SYS, COMMAND.COM + boot sector
#   $2 = a folder holding HIMEM.SYS, EMM386.EXE, NECCDD.SYS (or NECCD.SYS), AVSDRV.SYS, MSCDEX.EXE
#        (default: ~/PolicenautsMod/dos)
set -euo pipefail
M="$(cd "$(dirname "$0")/.." && pwd)"
DOSIMG="$1"; DRV="${2:-$M/dos}"
export MTOOLS_SKIP_CHECK=1 MTOOLS_NO_VFAT=1
OUT="$M/play/BOOT.hdm"; TMP="$(mktemp -d)"; mkdir -p "$M/play"
case "${DOSIMG##*.}" in
  d88|D88|88d) python3 -I "$M/tools/d88tool.py" tohdm "$DOSIMG" "$TMP/dos.hdm" ;;
  fdi|FDI) hdr=$(python3 -I -c "import struct,sys;print(struct.unpack_from('<I',open(sys.argv[1],'rb').read(16),8)[0])" "$DOSIMG")
           tail -c +$((hdr+1)) "$DOSIMG" > "$TMP/dos.hdm" ;;
  *) cp "$DOSIMG" "$TMP/dos.hdm" ;;
esac
[ "$(stat -f %z "$TMP/dos.hdm")" = 1261568 ] || { echo "Expected a 1.2MB (1232KB) 2HD image"; exit 1; }
mkdir -p "$TMP/sys"
for f in IO.SYS MSDOS.SYS COMMAND.COM; do mcopy -i "$TMP/dos.hdm" "::/$f" "$TMP/sys/$f"; done
# keep the DOS boot sector, wipe FATs + root dir, then re-add system files (IO.SYS must be first & contiguous)
python3 -I - "$TMP/dos.hdm" "$OUT" <<'PY'
import sys, struct
b = bytearray(open(sys.argv[1], 'rb').read())
bps, spc, res, nfat, nroot, tot, media, spf = struct.unpack_from('<HBHBHHBH', b, 11)
first = res * bps; root_end = (res + nfat * spf) * bps + nroot * 32
b[first:root_end] = bytes(root_end - first)
for k in range(nfat):
    o = (res + k * spf) * bps; b[o:o+3] = bytes([media, 0xFF, 0xFF])
b[root_end:] = bytes(len(b) - root_end)
open(sys.argv[2], 'wb').write(b)
PY
for f in IO.SYS MSDOS.SYS COMMAND.COM; do mcopy -i "$OUT" "$TMP/sys/$f" ::/; done
mattrib -i "$OUT" +h +s +r ::/IO.SYS ::/MSDOS.SYS
CD=""; for d in NECCDD.SYS NECCD.SYS; do [ -f "$DRV/$d" ] && { CD=$d; break; }; done
[ -n "$CD" ] || { echo "No NECCDD.SYS / NECCD.SYS in $DRV"; exit 1; }
[ -f "$DRV/MSCDEX.EXE" ] || { echo "Missing $DRV/MSCDEX.EXE"; exit 1; }
for f in MSCDEX.EXE $CD; do mcopy -o -i "$OUT" "$DRV/$f" ::/; done
OPT=""   # optional drivers: config lines only emitted when present
for f in HIMEM.SYS EMM386.EXE; do
  if [ -f "$DRV/$f" ]; then mcopy -o -i "$OUT" "$DRV/$f" ::/; OPT="$OPT$f "; else echo "WARNING: $f not found - skipped"; fi; done
if [ -f "$DRV/AVSDRV.SYS" ]; then mcopy -o -i "$OUT" "$DRV/AVSDRV.SYS" ::/; OPT="${OPT}AVSDRV.SYS "; else echo "WARNING: AVSDRV.SYS not found - no PCM voices"; fi
for f in ITP.EXE NAUTS.BAT; do mcopy -o -i "$OUT" "$M/extracted/floppy/$f" ::/; done
{ printf 'LASTDRIVE=Z\r\nFILES=20\r\nBUFFERS=10\r\nSHELL=A:\\COMMAND.COM A:\\ /P /E:1024\r\n'
  case "$OPT" in *HIMEM.SYS*) printf 'DEVICE=A:\\HIMEM.SYS\r\n';; esac
  case "$OPT" in *EMM386.EXE*) printf 'DEVICE=A:\\EMM386.EXE\r\n';; esac
  printf 'DEVICE=A:\\%s /D:CD_101\r\n' "$CD"
  case "$OPT" in *AVSDRV.SYS*) printf 'DEVICE=A:\\AVSDRV.SYS\r\n';; esac
  case "$OPT" in *HIMEM.SYS*) printf 'DOS=HIGH\r\n';; esac; } > "$TMP/CONFIG.SYS"
printf '@echo off\r\nA:MSCDEX /D:CD_101 /L:Q\r\nset COMSPEC=A:\\COMMAND.COM\r\nPATH=A:\;\r\nNAUTS /Pq:\\pac\\ /C\r\n' > "$TMP/AUTOEXEC.BAT"
mcopy -o -i "$OUT" "$TMP/CONFIG.SYS" "$TMP/AUTOEXEC.BAT" ::/
rm -rf "$TMP"; mdir -i "$OUT" ::; echo "Built $OUT (CD driver: $CD)"
