A=$(npm root -g)/asm80/asm80.js
node $A -m Z80 -t lst -o lite.lst $PWD/lite.asm > log.txt 2>&1 || { cat log.txt; exit 1; }
grep -q "Line:" log.txt && { cat log.txt; exit 1; }
node $A -m Z80 -t hex -o lite.hex $PWD/lite.asm >/dev/null 2>&1
python3 hex2com.py lite.hex LITE.COM
python3 - <<'PY'
# check: the table's two pieces are where "next" looks for them (the character - 30h, in
# the table's page, the file's last) and hold their handlers' low bytes; every handler they
# point at starts in that page; and the file ends with the table
import re
sym={}
for ln in open('lite.lst'):
    m=re.match(r'^([A-Z_0-9]+?)\s*([0-9A-F]{4})\s*$',ln)
    if m: sym[m.group(1)]=int(m.group(2),16)
com=open('LITE.COM','rb').read()
tabb=['H_DUP','H_DROP','H_LT','H_EQ','H_GT','H_KEY','H_FETCH']
taba=['H_STORE','H_STR','H_NUM','H_PRINT','H_SWAP','H_AND','H_EMIT','H_OPEN','H_CLOSE','H_MUL','H_ADD','H_CFETCH','H_SUB','H_CSTORE','H_DIV']
P=sym['HPAGE']*256
ok=(sym['TABB']==P+0x0A and sym['TABA']==P+0xF1 and sym['PADB']<=P+0x0A and P+0x11<=sym['PADA']<=P+0xF1
    and len(com)==P and com[P-0xF6:P-0xEF]==bytes(sym[n]&255 for n in tabb) and com[P-0x0F:P]==bytes(sym[n]&255 for n in taba))
bad=[n for n in tabb+taba if not (P<=sym[n]<P+0x0A or P+0x11<=sym[n]<P+0xF1)]
spare=sym['SPAREF']+P+0x0A-sym['PADB']+P+0xF1-sym['PADA']
print('table pieces ok' if ok else 'THE TABLE PIECES ARE NOT AT 0Ah AND F1h OF THEIR PAGE, OR THE CODE RUNS INTO THEM')
print('handlers ok. %d bytes: %d code, 22 table, %d spare' % (len(com), len(com)-22-spare, spare) if not bad else 'OUT OF PAGE: %s' % bad)
# the file's last byte is also the most characters a typed line may have (see rdln in lite.asm):
# with its CR LF the line must fit the page after the file
print('a typed line holds %d characters' % com[-1] if 124 <= com[-1] <= 253 else 'THE LAST BYTE IS NO GOOD AS A LINE LENGTH: %d' % com[-1])
PY
