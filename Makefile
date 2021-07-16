# Top level driver.

results/%.gcc.Ofast.elf: subjects/%.sh
	CC=gcc CFLAGS=-Ofast ./$< compile $@
	./$< binaries > $@.list

results/%.ddisasm.S: results/%.elf
	docker run --rm -v ./results:/results grammatech/ddisasm sh -c "ddisasm --asm /$@ /$<"

real-clean:
	rm results/*
