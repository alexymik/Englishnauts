#!/usr/bin/env python3
"""Policenauts (PC-98) PNAUTS.WLD pack reader / script codec.

Pack header (16 bytes):  'SCPK'|'LDPK'|'DTPK'..., u32 size, u16 pack#, u16 nchunks, ...
Chunk entry (16 bytes):  u16 type, u16 id, u32 offset(from pack start), u16 csize, u16 usize, u32 0
Chunk types with bit 0x2000 are compressed:
  u16 outsize, then LZSS: 2KB window zeroed, r=0x7DE, flag byte LSB-first (1=literal),
  ref = lo, hi -> pos = lo | (hi>>5)<<8, len = (hi & 0x1F) + 3
(Reverse-engineered from ITP.EXE overlay code @file 0x38FC9.)
"""
import struct, re, sys

def decompress(src):
    n = struct.unpack_from('<H', src, 0)[0]
    win = bytearray(0x800); r = 0x7DE; out = bytearray(); i = 2
    while len(out) < n:
        flags = src[i]; i += 1
        for b in range(8):
            if len(out) >= n: break
            if flags >> b & 1:
                c = src[i]; i += 1
                out.append(c); win[r] = c; r = (r + 1) & 0x7FF
            else:
                lo, hi = src[i], src[i+1]; i += 2
                pos = lo | (hi >> 5) << 8; ln = (hi & 0x1F) + 3
                for k in range(ln):
                    c = win[(pos + k) & 0x7FF]; out.append(c); win[r] = c; r = (r + 1) & 0x7FF
    return bytes(out[:n]), i

def compress(data):
    """Greedy LZSS encoder matching decompress()."""
    win = bytearray(0x800); r = 0x7DE
    out = bytearray(struct.pack('<H', len(data)))
    i = 0
    # hash of positions in output for match search (search via window contents)
    while i < len(data):
        flagpos = len(out); out.append(0); flags = 0
        for b in range(8):
            if i >= len(data): break
            best_len, best_pos = 0, 0
            maxlen = min(34, len(data) - i)
            if maxlen >= 3:
                # search window: candidates = all 2048 positions; restrict using first byte
                first = data[i]
                for p in range(0x800):
                    if win[p] != first: continue
                    # simulate copy (handles overlap with the bytes being written)
                    tmp = bytearray(win); rr = r; l = 0
                    while l < maxlen:
                        c = tmp[(p + l) & 0x7FF]
                        if c != data[i + l]: break
                        tmp[rr] = c; rr = (rr + 1) & 0x7FF; l += 1
                    if l > best_len:
                        best_len, best_pos = l, p
                        if l == maxlen: break
            if best_len >= 3:
                out += bytes([best_pos & 0xFF, ((best_pos >> 8) << 5) | (best_len - 3)])
                for k in range(best_len):
                    c = win[(best_pos + k) & 0x7FF]; win[r] = c; r = (r + 1) & 0x7FF
                i += best_len
            else:
                flags |= 1 << b; c = data[i]; out.append(c); win[r] = c; r = (r + 1) & 0x7FF; i += 1
        out[flagpos] = flags
    return bytes(out)

def packs(d):
    for m in re.finditer(b'(SCPK|LDPK|DTPK|UPPK)', d):
        o = m.start()
        if o % 0x800: continue
        magic = d[o:o+4]; _, num, n = struct.unpack_from('<IHH', d, o+4)
        for k in range(n):
            typ, cid, off, cs, us, _ = struct.unpack_from('<HHIHHI', d, o+16+16*k)
            yield magic.decode(), o, num, k, typ, cid, o+off, cs, us

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    for magic, o, num, k, typ, cid, off, cs, us in packs(d):
        if magic == 'SCPK': print(magic, num, hex(o), k, hex(typ), cid, hex(off), cs, us)
