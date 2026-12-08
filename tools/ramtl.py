import re, subprocess, sys
SW = bytes(((b & 0x77) | (b & 0x08) << 4 | (b & 0x80) >> 4) for b in range(256))
def run(*cmds):
    return subprocess.run(['tools/dbg.sh',*cmds],capture_output=True,text=True,timeout=60).stdout
def find1(b):
    out=run('findx '+b.hex(' '))
    a=[int(l.strip()[1:],16) for l in out.splitlines() if l.strip().startswith('P')]
    return a
def readp(addr,n):
    data=bytearray()
    for i in range(0,n,0x400):
        out=run(f'peek P{addr+i:X} {min(0x400,n-i):X}')
        for l in out.splitlines():
            l=l.strip()
            if l.startswith('P') and ':' in l: data+=bytes.fromhex(l.split(':',1)[1])
    return bytes(data)
def writep(addr,data,old=None):
    cmds=[]
    for i in range(0,len(data),32):
        chunk=data[i:i+32]
        if old is not None and old[i:i+32]==chunk: continue
        cmds.append(f'poke P{addr+i:X} {chunk.hex(" ")}')
    for j in range(0,len(cmds),150): run(*cmds[j:j+150])
    return len(cmds)
NL='＃Ｎ'.encode('cp932')
W=51
def wrap(t):
    # The game draws up to column 52, then draws one more half-width char at column 53 (garbled, lost)
    # and wraps. So every break must put a throwaway space at column 53.
    W=52
    out=b''; col=0
    for w in t.split(' '):
        wb=w.encode('ascii')
        if col==0 and not out:
            out+=wb; col=len(wb); continue
        if col+1+len(wb)<=W:
            out+=b' '+wb; col+=1+len(wb); continue
        gap=W-col
        out+=(b' '*(gap+1) if gap+1<=len(NL)+1 else NL+b' ')+wb
        col=len(wb)
    return out
sc=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else 'check'
tx=open(f'work/scripts/{sc}_1_2002.bin','rb').read()
if b'\x82' not in tx[:4]: tx=tx.translate(SW)
bc=open(f'work/scripts/{sc}_0_a001.bin','rb').read().translate(SW)
ta=find1(tx[:tx.find(b'\0')+1]); ba=find1(bc[:24])
print('text at',[hex(x) for x in ta],'bytecode at',[hex(x) for x in ba])
if len(ta)!=1 or len(ba)!=1: sys.exit('ambiguous/not loaded')
ta,ba=ta[0],ba[0]
rt=readp(ta,0xBFF0); rb=readp(ba,len(bc))
dt=sum(1 for a,b in zip(rt,tx) if a!=b); db=sum(1 for a,b in zip(rb,bc) if a!=b)
print('ram text diff bytes',dt,'ram bytecode diff bytes',db)
if mode!='apply': sys.exit()
strs=[];o=0
while True:
    e=tx.find(b'\0',o)
    if e<0: break
    strs.append((o,tx[o:e])); o=e+1
rows=[l.rstrip('\n').split('\t') for l in open(f'work/translation/{sc}.tsv',encoding='utf-8')]
assert len(rows)==len(strs)
ELL='…'.encode('cp932')
outs=[]
for (o,b),r in zip(strs,rows):
    en=r[2] if len(r)>2 else ''
    en=en.replace('--','-')
    outs.append(wrap(en) if en and en!=r[1] and en.isascii() else b)
LIMIT=0xBFF0
over=sum(len(x)+1 for x in outs)-LIMIT
for i,x in enumerate(outs):
    if over<=0: break
    if x.endswith(b'...') and x.isascii():
        outs[i]=x[:-3]+ELL; over-=1
print('ellipsis substitutions left over',over)
new=bytearray(); mp={}
for (o,b),x in zip(strs,outs):
    mp[o]=len(new); new+=x+b'\0'
print('new text size',len(new),'limit',LIMIT); assert len(new)<=LIMIT
new+=b'\0'*(LIMIT-len(new))
nb=bytearray(rb)
n=0
for m in re.finditer(rb'\x0f\x42..\x19\x00(..)',bc,re.S):
    old=int.from_bytes(m.group(1),'little')
    if old in mp:
        nb[m.start(1):m.start(1)+2]=mp[old].to_bytes(2,'little'); n+=1
print('refs remapped',n)
# write bytecode refs first? Write text first then refs quickly.
print('text pokes',writep(ta,bytes(new),rt))
print('bytecode pokes',writep(ba,bytes(nb),rb))
