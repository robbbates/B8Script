A=$(npm root -g)/asm80/asm80.js
node $A -m Z80 -t lst -o lite.lst $PWD/lite.asm > log.txt 2>&1 || { cat log.txt; exit 1; }
grep -q "Line:" log.txt && { cat log.txt; exit 1; }
node $A -m Z80 -t hex -o lite.hex $PWD/lite.asm >/dev/null 2>&1
python3 hex2com.py lite.hex LITE.COM
python3 - <<'PY'
# check: every handler TABLE points at starts in HPAGE, and TABLE is at 21h in that page
import re
sym={}
for ln in open('lite.lst'):
    m=re.match(r'^([A-Z_0-9]+)\s+([0-9A-F]{4})\s*$',ln)
    if m: sym[m.group(1)]=int(m.group(2),16)
hp=sym['H_ADD']>>8
names=['H_SWAP','H_AND','H_STORE','H_STR','H_NUM','H_PRINT','H_OPEN','H_CLOSE','H_ADD','H_SUB','H_DIGIT','H_DUP','H_DROP','H_LT','H_EQ','H_GT','H_KEY','H_FETCH','H_EMIT','H_CSTORE','H_CFETCH','H_MUL','H_DIV','NEXT']
bad=[n for n in names if sym[n]>>8!=hp and n!='NEXT']
t=sym['TABLE']; print('table page ok' if t==hp*256+0x21 else 'TABLE IS NOT AT 21h IN THE HANDLERS\' PAGE')
print('handlers ok, last start %04X' % max(sym[n] for n in names if n!='NEXT') if not bad else 'OUT OF PAGE: %s' % bad)
PY
