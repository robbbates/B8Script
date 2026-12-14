# The b8s runner, checked (b8s) and unchecked (b8su). See Appendix G of
# docs/implementing.md. The tests are run by ../testing/run_c.py.
CC ?= cc
CFLAGS ?= -std=c99 -O2 -Wall -Wextra -pedantic

all: b8s b8su

b8s: main.c src/b8s.c src/b8s.h
	$(CC) $(CFLAGS) -DCHECKED=1 -Isrc -o $@ main.c src/b8s.c

b8su: main.c src/b8s.c src/b8s.h
	$(CC) $(CFLAGS) -DCHECKED=0 -Isrc -o $@ main.c src/b8s.c

clean:
	rm -f b8s b8su b8s.exe b8su.exe

.PHONY: all clean
