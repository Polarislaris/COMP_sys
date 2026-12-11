CC      ?= gcc
CFLAGS  = -O2 -std=c11 -Wall -Wextra
LDLIBS  = -lm

all: mm mm_O0

# Main build used for the experiments (-O2)
mm: mm.c
	$(CC) $(CFLAGS) -o $@ $< $(LDLIBS)

# Optional: no optimization, to discuss compiler effects
mm_O0: mm.c
	$(CC) -O0 -std=c11 -Wall -Wextra -o $@ $< $(LDLIBS)

# Quick correctness check on small / non-multiple-of-T sizes
test: mm
	./mm 1 37 64 100 129

clean:
	rm -f mm mm_O0

.PHONY: all test clean
