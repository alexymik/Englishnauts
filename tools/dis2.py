import sys,struct,os
from capstone import *
d=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','extracted','floppy','ITP.EXE'),'rb').read()
md=Cs(CS_ARCH_X86,CS_MODE_16)
def dis(fileoff,n=60,base=None):
    base=fileoff if base is None else base
    for i,ins in enumerate(md.disasm(d[fileoff:fileoff+n*7],base)):
        if i>=n: break
        print(f'{ins.address:06x}: {ins.bytes.hex():14s} {ins.mnemonic} {ins.op_str}')
if __name__=='__main__': dis(int(sys.argv[1],16), int(sys.argv[2]) if len(sys.argv)>2 else 60)
