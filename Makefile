########################################################################
# Top level driver.

ISA_X64 = x86_64
ISA_ARM64 = aarch64
ISAS := $(ISA_X64) $(ISA_ARM64)

OS_UBUNTU20 := ubuntu20
OS_UBUNTU16 := ubuntu16
OS_LIST := $(OS_UBUNTU20) $(OS_UBUNTU16)

COMPILERS := clang gcc icx
OPT_FLAGS := O0 O1 O2 O3 Os Ofast
EXE_FLAGS := pie nopie static
STRIPPED := nostrip strip

OBF_FLAGS := fla sub bcf

########################################################################
# Timeouts
ZIPR_TIMEOUT ?= 4h
EGALITO_TIMEOUT ?= 4h
LIBFILTER_TIMEOUT ?= 4h
GENERIC_TIMEOUT ?= 4h
REOPT_TIMEOUT ?= 4h

with_timeout = rm -f $(1).timeout; /usr/bin/time -v -o $(1).time -- timeout $(3) $(2) || (/usr/bin/test $$? == 124 && echo $(3) > $(1).timeout && exit 124)

########################################################################
# Build binaries
pie_flags = $(shell echo $(1)|grep -q nopie && echo "-fno-pie" ||echo -fpie)

# clang/ollvm ->  "-nopie"
# others -> "-no-pie"
pie_ld_flags = $(shell (echo $(2) | grep -q nopie && ((echo $(1) | grep -q "clang\|ollvm" && echo 'LDFLAGS="-nopie"') \
                                                                                          || echo 'LDFLAGS="-no-pie"') \
                                                  || echo 'LDFLAGS="-pie"'))

opt_or_ollvm_flags = $(shell echo $(1)|sed 's/fla/-mllvm -fla/;s/sub/-mllvm -sub/;s/bcf/-mllvm -bcf -mllvm -bcf_prob=100/;s/O/-O/')

clang_if_ollvm = $(shell echo $(1)|sed 's/ollvm/clang/')

subject_deps_dir = $(shell echo $(1) | sed -E 's/.(gcc|clang|ollvm).*.elf/.gcc-clang.deps/;s/.icx.*.elf/.icx.deps/')

check_isa = case "$(1)" in $(ISA_X64)) uname -m | grep -q "x86_64" || (echo "please use x86_64 base image to build the binary" >&2 && false);; \
                           $(ISA_ARM64)) uname -m | grep -q "aarch64" || (echo "please use arm64 base image to build the binary" >&2 && false);; \
                           *) echo "unknown isa: $(1)" >&2 && false;; \
            esac

check_os = case "$(1)" in $(OS_UBUNTU20)) grep -q "Ubuntu 20.04" /etc/issue || (echo "please use Ubuntu 20.04 base image to build the binary" >&2 && false);; \
                          $(OS_UBUNTU16)) grep -q "Ubuntu 16.04" /etc/issue || (echo "please use Ubuntu 16.04 base image to build the binary" >&2 && false);; \
                          *) echo "unknown os: $(1)" >&2 && false;; \
           esac

# collect and update dependency .so so they would not point to the build directory
collect_and_update_dependency = \
	set -e; so_deps=$$$$(ldd $(2) | grep subjects/$(1)/ | sed -E 's|.*(subjects/$(1)/.*\.so.*)\s+.+|\1|') ; \
	if test ! -z "$$$$so_deps"; then \
		so_deps_dir=$$$$(readlink -f $$(call subject_deps_dir,$(2))); \
		mkdir -p $$$$so_deps_dir; \
		cp $$$$so_deps $$$$so_deps_dir; \
		patchelf --set-rpath $$$$so_deps_dir $(2); \
		for x in $$$$so_deps; \
			do patchelf --set-rpath $$$$so_deps_dir $$$$so_deps_dir/$$$$(basename $$$$x); \
		done; \
	fi

define make-binary-target
results/$1.$2.%.$3.$4.$5.elf: subjects/%.sh
	@$(call check_isa,$1)
	@$(call check_os,$2)
	env CC=$(call clang_if_ollvm,$3) \
        CFLAGS="$(call opt_or_ollvm_flags,$4) $(call pie_flags,$5)" $(call pie_ld_flags,$3,$5) \
        ./$$< compile $$@
	@$(call collect_and_update_dependency,$$*,$$@)
endef

$(foreach isa,$(ISAS), \
	$(foreach os,$(OS_LIST), \
		$(foreach compiler,$(COMPILERS), \
			$(foreach opt_flag,$(OPT_FLAGS), \
				$(foreach exe_flag,$(EXE_FLAGS), \
					$(eval $(call make-binary-target,$(isa),$(os),$(compiler),$(opt_flag),$(exe_flag))))))))

$(foreach obf_flag,$(OBF_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
		$(eval $(call make-binary-target,$(ISA_X64),$(OS_UBUNTU20),ollvm,$(obf_flag),$(exe_flag)))))

PRECIOUS_ELF = \
$(foreach isa,$(ISAS), \
	$(foreach os,$(OS_LIST), \
        $(foreach compiler,$(COMPILERS), \
            $(foreach opt_flag,$(OPT_FLAGS), \
                $(foreach exe_flag,$(EXE_FLAGS), \
                    results/$(isa).$(os).%.$(compiler).$(opt_flag).$(exe_flag).elf)))))

PRECIOUS_ELF += \
$(foreach isa,$(ISAS), \
	$(foreach os,$(OS_LIST), \
        $(foreach obf_flag,$(OBF_FLAGS), \
            $(foreach exe_flag,$(EXE_FLAGS), \
                results/$(isa).$(os).%.ollvm.$(obf_flag).$(exe_flag).elf))))

%.nostrip.elf: %.elf
	cp $< $@

%.strip.elf: %.elf
	strip -s $< -o $@

check_failed_cache = ([ ! -f $(1).failed ] || (echo "skipping previously failed target because '$(1).failed' is present" && false))
update_failed_cache = (rm -f $(1) && touch $(1).failed && false)

ddisasm_with_syntax = ddisasm --ir results/$(3).ddisasm.gtirb $(1) \
				   && gtirb-pprinter results/$(3).ddisasm.gtirb --syntax $(4) --asm $(2)
########################################################################
# Lift IR
results/%.ddisasm.S: results/%.elf
	@$(call check_failed_cache,$@)
	/usr/bin/time -v -o $@.time -- bash -c "\
	set -ex; \
	if echo $* | grep -q icx ; then \
		$(call ddisasm_with_syntax,$<,$@,$*,intel) ; \
	else \
		ddisasm -j 16 --asm $@ $< ; \
	fi" || $(call update_failed_cache,$@);

results/%.ddisasm.asm: results/%.exe
	@$(call check_failed_cache,$@)
	/usr/bin/time -v -o $@.time -- ddisasm -j 16 --asm $@ $< || $(call update_failed_cache,$@)

# begin chromium/ddisasm
#
CHROMIUM_SRC_DIR = results/chromium.clang.Ostar.pie.nostrip
CHROMIUM_DDISASM_DIR = $(CHROMIUM_SRC_DIR).ddisasm
CHROMIUM_SRC_SO = $(wildcard $(CHROMIUM_SRC_DIR)/*.so)
CHROMIUM_MAIN_EXE = chrome
CHROMIUM_DDISASM_SO = $(patsubst $(CHROMIUM_SRC_DIR)/%.so, $(CHROMIUM_DDISASM_DIR)/%.so, $(CHROMIUM_SRC_SO))

$(CHROMIUM_DDISASM_DIR)/%.S: $(CHROMIUM_SRC_DIR)/%
	mkdir -p $(CHROMIUM_DDISASM_DIR)
	ddisasm --asm $@ $<

$(CHROMIUM_DDISASM_DIR)/%.so: $(CHROMIUM_DDISASM_DIR)/%.so.S
	gcc -shared $< $(call libs,$(CHROMIUM_SRC_DIR)/$(shell basename $@)) -o $@

$(CHROMIUM_DDISASM_DIR)/$(CHROMIUM_MAIN_EXE): $(CHROMIUM_DDISASM_DIR)/$(CHROMIUM_MAIN_EXE).S $(CHROMIUM_DDISASM_SO)
	gcc $< $(call libs,$(CHROMIUM_SRC_DIR)/$(CHROMIUM_MAIN_EXE)) -o $@

$(CHROMIUM_DDISASM_DIR).rewritten.errno: $(CHROMIUM_DDISASM_DIR)/$(CHROMIUM_MAIN_EXE)
	$(call dump_errno,timeout 1m bash -c "$< --version | grep Chromium",$@)
#
# end of chromium/ddisasm

# begin firefoxium/ddisasm
#
FIREFOX_SRC_DIR = results/firefox.gcc.Ostart.nopie.nostrip
FIREFOX_DDISASM_DIR = $(FIREFOX_SRC_DIR).ddisasm
FIREFOX_SRC_SO = $(wildcard $(FIREFOX_SRC_DIR)/*.so)
FIREFOX_MAIN_EXE = firefox
FIREFOX_IMPL_EXE = firefox-bin
FIREFOX_DDISASM_SO = $(patsubst $(FIREFOX_SRC_DIR)/%.so, $(FIREFOX_DDISASM_DIR)/%.so, $(FIREFOX_SRC_SO))

$(FIREFOX_DDISASM_DIR)/%.S: $(FIREFOX_SRC_DIR)/%
	mkdir -p $(FIREFOX_DDISASM_DIR)
	ddisasm --asm $@ $<

$(FIREFOX_DDISASM_DIR)/%.so: $(FIREFOX_DDISASM_DIR)/%.so.S
	gcc -shared $< $(call libs,$(FIREFOX_SRC_DIR)/$(shell basename $@)) -o $@

$(FIREFOX_DDISASM_DIR)/$(FIREFOX_IMPL_EXE): $(FIREFOX_DDISASM_DIR)/$(FIREFOX_IMPL_EXE).S
	gcc $< $(call libs,$(FIREFOX_SRC_DIR)/$(FIREFOX_IMPL_EXE)) -o $@

$(FIREFOX_DDISASM_DIR)/$(FIREFOX_MAIN_EXE): $(FIREFOX_DDISASM_DIR)/$(FIREFOX_MAIN_EXE).S $(FIREFOX_DDISASM_DIR)/$(FIREFOX_IMPL_EXE) $(FIREFOX_DDISASM_SO)
	gcc $< $(call libs,$(FIREFOX_SRC_DIR)/$(FIREFOX_MAIN_EXE)) -o $@

$(FIREFOX_DDISASM_DIR).rewritten.errno: $(FIREFOX_DDISASM_DIR)/$(FIREFOX_MAIN_EXE)
	$(call dump_errno,timeout 1m bash -c "$< --version | grep Firefox",$@)
#
# end of firefox/ddisasm

results/%.retrowrite.S: results/%.elf
	@$(call check_failed_cache,$@)
	[ -f $< ] && (/usr/bin/time -v -o $@.time -- env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LD_LIBRARY_PATH=/usr/local/lib /retrowrite/retrowrite $< $@ || $(call update_failed_cache,$@))

results/%.uroboros.S: results/%.elf
	@$(call check_failed_cache,$@)
	[ -f $< ] && (/usr/bin/time -v -o $@.time -- uroboros $< $@ || $(call update_failed_cache,$@))

results/%.multiverse.rewritten: results/%.elf
	@$(call check_failed_cache,$@)
	[ -f $< ] && (cp $< /multiverse/target.elf && /usr/bin/time -v -o $@.time -- bash -c "cd /multiverse && python2 multiverse.py --execonly --arch x86-64 target.elf" || $(call update_failed_cache,$@))
	mv -f /multiverse/target.elf-r $@

results/%.mctoll.ll: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- /llvm-project/build/bin/llvm-mctoll -d --include-files="/usr/include/stdio.h" -o $@ $<

results/%.reopt.ll: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,reopt --export-llvm $@ $<,$(REOPT_TIMEOUT)) || $(call update_failed_cache,$@)

results/%.reopt.rewritten: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,reopt -o $@ $<,$(REOPT_TIMEOUT)) || $(call update_failed_cache,$@)

results/%.mcsema.bc: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- mcsema-lift $< $@

results/%.zipr.rewritten: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,/opt/ps_zipr/tools/pszr $< $@,$(ZIPR_TIMEOUT)) || $(call update_failed_cache,$@)

results/%.zipr.afl: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,bash /run_zafl.sh $(shell pwd)/$< $(shell pwd)/$@,$(ZIPR_TIMEOUT)) || $(call update_failed_cache,$@)

results/%.egalito.rewritten: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,/egalito/app/etelf -m $< $@,$(EGALITO_TIMEOUT)) || $(call update_failed_cache,$@)

results/%.egalito.afl: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,bash -c "cd /egalito/app && ./etcoverage $(shell pwd)/$< $(shell pwd)/$@",$(EGALITO_TIMEOUT)) || $(call update_failed_cache,$@)

results/%.libfilter.rewritten: results/%.elf
	@$(call check_failed_cache,$@)
	cp $< $@.int
	$(call with_timeout,$@,/libfilter/app/libfilter_main -l _libfilter/$@.lib $@.int,$(LIBFILTER_TIMEOUT)) || $(call update_failed_cache,$@)
	mv $@.int $@

results/%.generic.rewritten: results/%.elf
	@$(call check_failed_cache,$@)
	$(call with_timeout,$@,$(LIFT_COMMAND) $< $@,$(GENERIC_TIMEOUT)) || $(call update_failed_cache,$@)

dump_errno=($(1) && echo $$? > $(2)) || echo $$? > $(2)

afl_fuzz_smoke=set -e; afl_args=$$(subjects/$(call subject_name,$(1)).sh afl-args $(1)); $(call dump_errno,timeout 2m tools/afl-fuzz-smoke.sh $$afl_args,$(2))

results/%.afl.errno: results/%.afl
	$(call afl_fuzz_smoke,$<,$@)

# Extract dependency libs and RUNPATH
libs = $(shell ldd $(1) \
	|sed 's/^\s.*=>\s//;s/(0x[a-f0-9]*)$$//' \
	|grep "^\s*/" \
	|tr '\n' ' ' \
    && readelf -d $(1) | grep -E "RUNPATH|RPATH" | sed 's/^.*\[/-Wl,-rpath=/;s/\]$$//')

base = $(basename $(basename $(1))).elf
pie = $(shell file $(1)|grep -q "LSB executable" && echo -no-pie)

results/%.rewritten: results/%.S
	@$(call check_failed_cache,$@)
	[ -f $< ] && (gcc $< $(call libs,$(call base,$<)) $(call pie,$(call base,$<)) -o $@ || $(call update_failed_cache,$@))
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/%.rewritten: results/%.ll
	[ -f $< ] && clang -o $@ $<
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/%.rewritten: results/%.bc
	[ -f $< ] && mcsema-reassemble $< $@
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/%.ddisasm.att.S: results/%.elf
	@$(call check_failed_cache,$@)
	/usr/bin/time -v -o $@.time -- bash -c "$(call ddisasm_with_syntax,$<,$@,$*,att)" || $(call update_failed_cache,$@)

results/%.ddisasm.afl: results/%.ddisasm.att.S
	@$(call check_failed_cache,$@)
	/usr/bin/time -v -o $@.time -- compilers/afl-as/afl-ins-as.sh $< $@ $(call libs,$(call base,$@)) $(call pie,$(call base,$@)) || $(call update_failed_cache,$@)

results/%.ddisasm.afl: results/%.ddisasm.S
	@echo "results/$*.ddisasm.att.S is not present, cannot produce $@"
	exit 1

results/%.afl: results/%.S
	@$(call check_failed_cache,$@)
	[ -f $< ] && (compilers/afl-as/afl-ins-as.sh $< $@ $(call libs,$(call base,$<)) $(call pie,$(call base,$<)) || $(call update_failed_cache,$@))
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/%.afl: results/%.ll
	@$(call check_failed_cache,$@)
	afl-clang -o $@ $< || $(call update_failed_cache,$@)

results/hello%.map: results/hello%.afl
	afl-showmap -o $@ -- $<

results/sqlite%.map: results/sqlite%.afl
	afl-showmap -o $@ -- $< --version

results/nginx%.map: results/nginx%.afl
	afl-showmap -o $@ -- $< -h

########################################################################
# Metrics

results/%.size: results/%
	bloaty --csv $< > $@

subject_name = $(shell basename $(1) | sed -E 's/[^.]+\.[^.]+\.([^.]+).*/\1/')

results/%.func: results/% results/%.errno
	@errno_path=$(word 2,$^); /usr/bin/test $$(cat $$errno_path) "==" 0 || (echo "skipping evaluation because non-zero '$$errno_path' is present" && false)
	$(call dump_errno,$(call with_timeout,$@,./subjects/$(call subject_name,$<).sh evaluate $<,1h),$@)

results/%.errno: results/%
	$(call dump_errno,timeout 1m ./subjects/$(call subject_name,$<).sh smoke-test $<,$@)

########################################################################
# Default rule. Without it the default will be the next one - `real-clean`.
# You surely don't want `real-clean` your results by default.
all:
	@echo "Use 'make <results/subject.compiler.optimize.pie.*>' to build specific target binary"
	@exit 1

########################################################################
# Maintenance
real-clean:
	rm results/*

.PRECIOUS: $(PRECIOUS_ELF) %.strip.elf %.nostrip.elf results/%.errno results/%.ddisasm.S results/%.ddisasm.att.S results/%.ddisasm.afl results/%.egalito.afl results/%.retrowrite.S results/%.afl results/%.zipr.afl results/%.uroboros.S results/%.uroboros.afl results/%.multiverse.S results/%.multiverse.afl results/%.mctoll.ll results/%.mcsema.bc results/%.mcsema.bc results/%.rewritten results/%.zipr.rewritten
