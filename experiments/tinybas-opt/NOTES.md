# Working notes (folded into README.md at the end)

Sieve cycles, Z80 small / fast:
- TINYBAS 618.4 / 236.1
- v1 tables + Y{] dispatch, byte tables, keyword groups: 269.9 / 113.6 (entry 76.8 -> 11.6 small)
- v2 E chain of tail calls, numbers via table k, no blanks in handler strings, x=5 stop: 243.8 / 103.3
- v3 NEXT with ^ and D word, GOTO cache, K in a handler: 225.6 / 94.9 (session 22.5 -> 25.7: cache clear)
- v3b clear only the addresses: 224.9 / 94.5, session 24.1
- v4 permanent mark (E = one tail dispatch), z handlers take c (k reuses z), ) by table: 203.7 / 85.9

Tried/rejected:
- Q from the current line when the target is ahead: TINYBAS's direct-mode GOSUB+RETURN leaves r=1
  with a stale c; starting from c could then differ. Small gain anyway on short programs.
- IF false: jump to the CR by the line length (c+len-1): same stale-c problem; gain ~1%.
- Per-group reduce tables for binary operators: the code to push can't wait on the return stack
  across tail calls; a memory cell costs more than the skip it saves (equal on small, worse on fast).
- Chaining statements by tail calls: saves ~3 steps a statement only.
- Recursive-descent E: 35 nested brackets in a 72-character line would need ~70 return-stack
  entries; TINYBAS's byte stack takes them. Behaviour would change.
- Binary numbers in the stored line: lines would get longer, so memory would run out sooner.
