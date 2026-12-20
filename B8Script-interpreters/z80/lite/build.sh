A=$(npm root -g)/asm80/asm80.js
node $A -m Z80 -t lst -o lite.lst $PWD/lite.asm > log.txt 2>&1 || { cat log.txt; exit 1; }
grep -q "Line:" log.txt && { cat log.txt; exit 1; }
node $A -m Z80 -t hex -o lite.hex $PWD/lite.asm >/dev/null 2>&1
python3 hex2com.py lite.hex LITE.COM
python3 - <<'PY'
# check: the table's two pieces are where "next" looks for them (the character - 30h, in
# page 2) and hold their handlers' low bytes; every handler they point at starts in page 2
import re
sym={}
for ln in open('lite.lst'):
    m=re.match(r'^([A-Z_0-9]+?)\s*([0-9A-F]{4})\s*$',ln)
    if m: sym[m.group(1)]=int(m.group(2),16)
com=open('LITE.COM','rb').read()
tabb=['H_DUP','H_DROP','H_LT','H_EQ','H_GT','H_KEY','H_FETCH']
taba=['H_STORE','H_STR','H_NUM','H_PRINT','H_SWAP','H_AND','H_EMIT','H_OPEN','H_CLOSE','H_MUL','H_ADD','H_CFETCH','H_SUB','H_CSTORE','H_DIV']
ok=(sym['HPAGE']==2 and sym['TABB']==0x20A and sym['TABA']==0x2F1 and sym['PADB']<=0x20A and 0x211<=sym['PADA']<=0x2F1
    and len(com)==512 and com[0x10A:0x111]==bytes(sym[n]&255 for n in tabb) and com[0x1F1:0x200]==bytes(sym[n]&255 for n in taba))
bad=[n for n in tabb+taba if not (0x200<=sym[n]<0x20A or 0x211<=sym[n]<0x2F1)]
print('table pieces ok' if ok else 'THE TABLE PIECES ARE NOT AT 20Ah AND 2F1h, OR THE CODE RUNS INTO THEM')
print('handlers ok, spare bytes: %d' % (sym['SPARE']+0x20A-sym['PADB']+0x2F1-sym['PADA']) if not bad else 'OUT OF PAGE: %s' % bad)
PY
