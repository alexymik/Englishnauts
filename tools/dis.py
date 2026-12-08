import sys,struct
from capstone import *
d=open('extracted/floppy/ITP.EXE','rb').read()
IMG=d[0x1400:]
md=Cs(CS_ARCH_X86,CS_MODE_16)
def dis(start,n=60):
    for i,ins in enumerate(md.disasm(IMG[start:start+n*6],start)):
        if i>=n: break
        print(f'{ins.address:06x}: {ins.bytes.hex():14s} {ins.mnemonic} {ins.op_str}')
if __name__=='__main__': dis(int(sys.argv[1],16), int(sys.argv[2]) if len(sys.argv)>2 else 60)
