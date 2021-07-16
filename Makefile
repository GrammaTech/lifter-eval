# Top level driver.

results/%.gcc.Ofast.elf: subjects/%.sh
	CC=gcc CFLAGS=-Ofast ./$< compile $@
