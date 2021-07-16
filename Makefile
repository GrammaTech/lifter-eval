########################################################################
# Top level driver.

########################################################################
# Build binaries
results/%.gcc.Ofast.elf: subjects/%.sh
	env CC=gcc CFLAGS=-Ofast ./$< compile $@
	./$< binaries > $@.list

results/%.clang.O0.elf: subjects/%.sh
	env CC=clang CFLAGS=-O0 ./$< compile $@
	./$< binaries > $@.list

########################################################################
# Lift IR
results/%.foo.S: results/%.elf
	docker run --rm -v $$(pwd)/results:/results bar/foo sh -c "foo --asm /$@ /$<"

results/%.ddisasm.S: results/%.elf
	ddisasm --asm $@ $<

libs = $(shell ldd $(1)|grep -v "\(libc\|ld-linux\|linux-vdso\)"|sed 's/^.*lib/-l/;s/.so.*$$//'|tr '\n' ' ')
base = $(basename $(basename $(1))).elf

results/%.rewritten: results/%.S
	gcc $< $(call libs,$(call base,$<)) -o $@

########################################################################
# Maintenance
real-clean:
	rm results/*
