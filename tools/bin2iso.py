#!/usr/bin/env python3
"""Convert MODE1/2352 raw track to 2048-byte ISO (and back: iso2bin re-generates EDC/ECC-less? see notes)."""
import sys
src, dst = sys.argv[1], sys.argv[2]
with open(src,'rb') as f, open(dst,'wb') as o:
    while True:
        s = f.read(2352)
        if len(s) < 2352: break
        assert s[15] == 1, "not mode1"
        o.write(s[16:16+2048])
