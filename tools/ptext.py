#!/usr/bin/env python3
"""Policenauts PC-98 script text codec: Shift-JIS with bits 3 and 7 of every byte swapped."""
import sys
SW = bytes(((b & 0x77) | (b & 0x08) << 4 | (b & 0x80) >> 4) for b in range(256))
def unswap(b): return bytes(b).translate(SW)
swap = unswap  # involution
def dec(b):
    out = []; i = 0; raw = unswap(b)
    while i < len(raw):
        c = raw[i]
        if c == 0: out.append('⏎\n'); i += 1; continue
        if (0x81 <= c <= 0x9f or 0xe0 <= c <= 0xef) and i + 1 < len(raw):
            try: out.append(raw[i:i+2].decode('cp932')); i += 2; continue
            except UnicodeDecodeError: pass
        out.append('{%02x}' % b[i]); i += 1
    return ''.join(out)
if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read()
    s = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0
    e = int(sys.argv[3], 0) if len(sys.argv) > 3 else len(b)
    print(dec(b[s:e]))
