#!/usr/bin/env python3
"""Inspect / extract / patch files inside a PC-98 MODE1/2352 CD track (ISO9660).

  cdpatch.py ls      track1.bin
  cdpatch.py extract track1.bin PAC/PNAUTS.WLD out.wld
  cdpatch.py patch   track1.bin PAC/PNAUTS.WLD new.wld     (in place; new file must fit in the
                                                            sectors the old one used; EDC/ECC regenerated)
"""
import struct, sys

SECT = 2352

# ---- EDC / ECC (CD-ROM Mode 1) ----
EDC_LUT = []
for i in range(256):
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC_LUT.append(e)
ECC_F = [0]*256; ECC_B = [0]*256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0)
    ECC_F[i] = j & 0xFF
    ECC_B[i ^ j & 0xFF] = i

def edc(data):
    e = 0
    for b in data: e = (e >> 8) ^ EDC_LUT[(e ^ b) & 0xFF]
    return e

def ecc_block(sec, major, minor, mmult, minc, dst):
    size = major * minor
    for m in range(major):
        idx = (m >> 1) * mmult + (m & 1)
        a = b = 0
        for _ in range(minor):
            t = sec[12 + idx]
            idx += minc
            if idx >= size: idx -= size
            a ^= t; b ^= t; a = ECC_F[a]
        a = ECC_B[ECC_F[a] ^ b]
        sec[dst + m] = a; sec[dst + m + major] = a ^ b

def fix_sector(sec):
    struct.pack_into('<I', sec, 0x810, edc(sec[0:0x810]))
    sec[0x814:0x81C] = b'\0' * 8
    ecc_block(sec, 86, 24, 2, 86, 0x81C)   # P
    ecc_block(sec, 52, 43, 86, 88, 0x8C8)  # Q

# ---- ISO9660 ----
def read_user(f, lba, n=1):
    out = bytearray()
    for i in range(n):
        f.seek((lba + i) * SECT + 16); out += f.read(2048)
    return bytes(out)

def walk(f):
    pvd = read_user(f, 16)
    assert pvd[1:6] == b'CD001'
    root = pvd[156:190]
    stack = [('', struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0])]
    while stack:
        path, lba, size = stack.pop()
        data = read_user(f, lba, (size + 2047) // 2048)
        p = 0
        while p < len(data):
            ln = data[p]
            if ln == 0:
                p = (p // 2048 + 1) * 2048; continue
            flba, fsize = struct.unpack_from('<I', data, p+2)[0], struct.unpack_from('<I', data, p+10)[0]
            flags = data[p+25]; nl = data[p+32]; name = data[p+33:p+33+nl]
            if name not in (b'\0', b'\1'):
                n = name.decode('ascii').split(';')[0]
                full = f'{path}/{n}' if path else n
                rec_off = lba * SECT + 16 + p  # works because records don't straddle sectors
                rec_off = (lba + p // 2048) * SECT + 16 + p % 2048
                if flags & 2: stack.append((full, flba, fsize))
                else: yield full, flba, fsize, rec_off
            p += ln

def find(f, name):
    for n, lba, size, rec in walk(f):
        if n.upper() == name.upper().strip('/'): return lba, size, rec
    sys.exit(f'not found: {name}')

def main():
    cmd, binf = sys.argv[1], sys.argv[2]
    if cmd == 'ls':
        with open(binf, 'rb') as f:
            for n, lba, size, _ in walk(f): print(f'{lba:8d} {size:12d}  {n}')
    elif cmd == 'extract':
        with open(binf, 'rb') as f:
            lba, size, _ = find(f, sys.argv[3])
            data = read_user(f, lba, (size + 2047) // 2048)[:size]
        open(sys.argv[4], 'wb').write(data)
    elif cmd == 'patch':
        new = open(sys.argv[4], 'rb').read()
        with open(binf, 'r+b') as f:
            lba, size, rec = find(f, sys.argv[3])
            if (len(new) + 2047) // 2048 > (size + 2047) // 2048:
                sys.exit(f'new file ({len(new)}) is larger than the space the original uses ({size} bytes, '
                         f'{(size+2047)//2048} sectors); a full rebuild would be needed')
            changed = 0
            for i in range((max(len(new), size) + 2047) // 2048):
                chunk = new[i*2048:(i+1)*2048].ljust(2048, b'\0')
                f.seek((lba + i) * SECT); sec = bytearray(f.read(SECT))
                if sec[16:2064] != chunk:
                    sec[16:2064] = chunk; fix_sector(sec)
                    f.seek((lba + i) * SECT); f.write(sec); changed += 1
            if len(new) != size:  # update both-endian size in directory record
                f.seek(rec + 10); f.write(struct.pack('<I', len(new)) + struct.pack('>I', len(new)))
                s = (rec - 16) // SECT
                f.seek(s * SECT); sec = bytearray(f.read(SECT)); fix_sector(sec)
                f.seek(s * SECT); f.write(sec)
        print(f'patched {sys.argv[3]}: {changed} sector(s) rewritten')
    elif cmd == 'selftest':  # verify EDC/ECC routine against existing sectors
        with open(binf, 'rb') as f:
            for lba in (0, 16, 1000, 100000):
                f.seek(lba * SECT); sec = bytearray(f.read(SECT)); orig = bytes(sec)
                fix_sector(sec); print(lba, 'OK' if bytes(sec) == orig else 'MISMATCH')

if __name__ == '__main__': main()
