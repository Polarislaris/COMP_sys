bench: cache.c
	gcc -std=c11 -O3 -Wall -Wextra cache.c -lm -o bench

.PHONY: run plot test clean
run:
	bash run.sh
plot:
	python3 plot.py
test: bench
	python3 summarize.py
clean:
	$(RM) bench
