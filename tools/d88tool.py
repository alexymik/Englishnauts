#!/usr/bin/env python3
"""D88 <-> raw (HDM-style) converter for PC-98 floppy images.
usage: d88tool.py tohdm in.d88 out.hdm
       d88tool.py tod88 in.hdm template.d88 out.d88   (writes raw sectors back into a D88 using template's layout)
"""
import struct, sys

def parse(d88):
    data = open(d88,'rb').read()
    offs = struct.unpack_from('<164I', data, 0x20)
    tracks = []
    for t, off in enumerate(offs):
        if off == 0: continue
        p = off; secs = []
        nsec = struct.unpack_from('<H', data, p+4)[0]
        for _ in range(nsec):
            c,h,r,n,ns,dens,dele,st = struct.unpack_from('<BBBBHBBB', data, p)
            size = struct.unpack_from('<H', data, p+14)[0]
            secs.append((c,h,r,p+16,size))
            p += 16 + size
        tracks.append(sorted(secs, key=lambda s:s[2]))
    return bytearray(data), tracks

def tohdm(src, dst):
    data, tracks = parse(src)
    with open(dst,'wb') as f:
        for secs in tracks:
            for c,h,r,p,size in secs: f.write(data[p:p+size])

def tod88(hdm, tmpl, dst):
    raw = open(hdm,'rb').read()
    data, tracks = parse(tmpl); i = 0
    for secs in tracks:
        for c,h,r,p,size in secs:
            data[p:p+size] = raw[i:i+size]; i += size
    assert i == len(raw), f"size mismatch {i} vs {len(raw)}"
    open(dst,'wb').write(data)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'tohdm': tohdm(sys.argv[2], sys.argv[3])
    elif cmd == 'tod88': tod88(*sys.argv[2:5])
