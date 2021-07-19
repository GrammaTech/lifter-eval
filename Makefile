########################################################################
# Top level driver.

COMPILERS := clang gcc icc
OPT_FLAGS := O0 O1 O2 O3 Os Ofast
EXE_FLAGS := Fpie Fnopie static
STRIPPED := nostrip strip

SUBJECTS := hello sqlite

TOOLS :=		\
	ddisasm		\
	uroboros	\
	egalito		\
	zipr

METRICS := size

all: metrics

BINARIES := $(foreach subject,$(SUBJECTS), \
	$(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
	$(foreach strip,$(STRIPPED), \
		results/$(subject).$(compiler).$(opt_flag).$(exe_flag).$(strip).elf)))))
binaries: $(BINARIES)

IRS := $(foreach subject,$(SUBJECTS), \
	$(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
	$(foreach tool,$(TOOLS), \
		results/$(subject).$(compiler).$(opt_flag).$(exe_flag).$(tool).S)))))
irs: $(IRS)

REWRITTEN := $(foreach subject,$(SUBJECTS), \
	$(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
	$(foreach tool,$(TOOLS), \
		results/$(subject).$(compiler).$(opt_flag).$(exe_flag).$(tool).rewritten)))))
rewritten: $(REWRITTEN)

METRICS := $(foreach subject,$(SUBJECTS), \
	$(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
	$(foreach tool,$(TOOLS), \
	$(foreach metric,$(METRICS), \
		results/$(subject).$(compiler).$(opt_flag).$(exe_flag).$(tool).rewritten.$(metric)))))))
metrics: $(METRICS)

.PRECIOUS: results/%.S results/%.elf

########################################################################
# Build binaries
define make-binary-target
results/%.$1.$2.$3.elf: subjects/%.sh
	env CC=$1 CFLAGS="$(addprefix -,$2) $(addprefix -,$3)" ./$$< compile $$@
	./$$< binaries > $$@.list
endef
$(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
		$(foreach exe_flag,$(EXE_FLAGS), \
			$(eval $(call make-binary-target,$(compiler),$(opt_flag),$(exe_flag))))))

%.nostrip.elf: %.elf
	cp $< $@

%.strip.elf: %.elf
	strip -s $< -o $@

########################################################################
# Lift IR
results/%.foo.S: results/%.elf
	docker run --rm -v $$(pwd)/results:/results bar/foo sh -c "foo --asm /$@ /$<"

results/%.ddisasm.S: results/%.elf
	/usr/bin/time -v -o $@.time -- ddisasm --asm $@ $<

results/%.retrowrite.S: results/%.elf
	/usr/bin/time -v -o $@.time -- /retrowrite/retrowrite $< $@

libs = $(shell ldd $(1)|grep -v "\(libc\|ld-linux\|linux-vdso\)"|sed 's/^.*lib/-l/;s/.so.*$$//'|tr '\n' ' ')
base = $(basename $(basename $(1))).elf

results/%.rewritten: results/%.S
	gcc $< $(call libs,$(call base,$<)) -o $@

########################################################################
# Metrics

results/%.size: results/%
	bloaty --csv $< > $@

subject_name = $(shell basename $(1)|sed 's/\..*$//')

results/%.func: results/%
	./subjects/$(call subject_name $<).sh evaluate $<
	echo $$? > $@

########################################################################
# Maintenance
real-clean:
	rm results/*
