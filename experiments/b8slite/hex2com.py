import sys
mem={}
for ln in open(sys.argv[1]):
    ln=ln.strip()
    if not ln.startswith(':'): continue
    b=bytes.fromhex(ln[1:]); n,a,t=b[0],b[1]<<8|b[2],b[3]
    if t==0:
        for i in range(n): mem[a+i]=b[4+i]
lo,hi=0x100,max(mem)+1
open(sys.argv[2],'wb').write(bytes(mem.get(a,0) for a in range(lo,hi)))
print(sys.argv[2], hi-lo, 'bytes')
