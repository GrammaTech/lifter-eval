########################################################################
# Top level driver.

COMPILERS := clang gcc icx
OPT_FLAGS := O0 O1 O2 O3 Os Ofast
EXE_FLAGS := pie nopie static
STRIPPED := nostrip strip

OBF_FLAGS := fla sub bcf

########################################################################
# Build binaries
pie_flags = $(shell echo $(1)|grep -q nopie && echo "-fno-pie" ||echo -fpie)
pie_ld_flags = $(shell echo $(1)|grep -q nopie && echo 'LDFLAGS="-no-pie"' ||echo 'LDFLAGS="-pie"')

define make-binary-target

# compile using shell script
results/%.$1.$2.$3.elf: subjects/%.sh
	env CC=$1 CFLAGS="$(addprefix -,$2) $(call pie_flags,$3)" $(call pie_ld_flags,$3) ./$$< compile $$@
	./$$< binaries > $$@.list

# compile using python script
results/%.$1.$2.$3.elf: subjects/%.py
	env CC=$1 CFLAGS="$(addprefix -,$2) $(call pie_flags,$3)" $(call pie_ld_flags,$3) ./$$< compile $$@
	./$$< binaries > $$@.list
endef
$(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
		$(foreach exe_flag,$(EXE_FLAGS), \
			$(eval $(call make-binary-target,$(compiler),$(opt_flag),$(exe_flag))))))

PRECIOUS_ELF = $(foreach compiler,$(COMPILERS), \
	$(foreach opt_flag,$(OPT_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
		results/%.$(compiler).$(opt_flag).$(exe_flag).elf)))

ollvm_flags = $(shell echo $(1)|sed 's/fla/-mllvm -fla/;s/sub/-mllvm -sub/;s/bcf/-mllvm -bcf -mllvm -bcf_prob=100/')

define make-ollvm-target
results/%.ollvm.$1.$2.elf: subjects/%.sh
	env CC=clang CFLAGS="$(call ollvm_flags,$1) $(call pie_flags,$2)" $(call pie_ld_flags,$3) ./$$< compile $$@
	./$$< binaries > $$@.list
endef
$(foreach obf_flag,$(OBF_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
		$(eval $(call make-ollvm-target,$(obf_flag),$(exe_flag)))))

PRECIOUS_ELF += $(foreach obf_flag,$(OBF_FLAGS), \
	$(foreach exe_flag,$(EXE_FLAGS), \
		results/%.ollvm.$(obf_flag).$(exe_flag).elf))

CAN_ONLY_PIE = lighttpd memcached openssh redis
define make-can-only-pie-target
results/$1.$2.$3.nopie.elf:
	@echo "$1 does not build non-PIE";exit 2
endef
$(foreach subject,$(CAN_ONLY_PIE), \
	$(foreach compiler,$(COMPILERS), \
		$(foreach opt_flag,$(OPT_FLAGS), \
			$(eval $(call make-can-only-pie-target,$(subject),$(compiler),$(opt_flag))))))

results/squid.clang.O3.pie.elf results/squid.clang.Ofast.pie.elf results/squid.clang.Os.pie.elf:
	@echo "$@ does not build PIE";exit 2

CAN_ONLY_GCC = gnome-calculator
OTHER_COMPILERS = clang icx
define make-can-only-gcc-target
results/$1.$2.$3.$4.elf:
	@echo "$1 does not build non-GCC";exit 2
endef
$(foreach subject,$(CAN_ONLY_GCC), \
	$(foreach compiler,$(OTHER_COMPILERS), \
		$(foreach opt_flag,$(OPT_FLAGS), \
			$(foreach exe_flag,$(EXE_FLAGS), \
				$(eval $(call make-can-only-gcc-target,$(subject),$(compiler),$(opt_flag),$(exe_flag)))))))

%.nostrip.elf: %.elf
	cp $< $@

%.strip.elf: %.elf
	strip -s $< -o $@

########################################################################
# Lift IR
results/%.ddisasm.S: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- ddisasm -j 16 --asm $@ $<

results/%.retrowrite.S: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LD_LIBRARY_PATH=/usr/local/lib /retrowrite/retrowrite $< $@

results/%.uroboros.S: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- uroboros $< $@

results/%.multiverse.S: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- python2 /multiverse/multiverse.py --execonly --arch x86-64 $<; mv $<-r $@

results/%.mctoll.ll: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- /llvm-project/build/bin/llvm-mctoll -d --include-files="/usr/include/stdio.h" -o $@ $<

results/%.mcsema.bc: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- mcsema-lift $< $@

results/%.zipr.rewritten: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- /opt/ps_zipr/tools/pszr $< $@

results/%.egalito.rewritten: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- /egalito/app/etelf -m $< $@

libs = $(shell ldd $(1) \
	|grep -v "\(libc\.\|ld-linux\|linux-vdso\.\)" \
	|sed 's/libevent-2.1/libevent/g' \
        |sed 's/libevent_pthreads-2.1/libevent_pthreads/g' \
	|sed 's/^.*lib/-l/;s/.so.*$$//' \
	|tr '\n' ' ')
base = $(basename $(basename $(1))).elf
pie = $(shell file $(1)|grep -q "LSB executable" && echo -no-pie)

results/%.rewritten: results/%.S
	[ -f $< ] && gcc $< $(call libs,$(call base,$<)) $(call pie,$(call base,$<)) -o $@
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/%.rewritten: results/%.ll
	[ -f $< ] && clang -o $@ $<
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/%.rewritten: results/%.bc
	[ -f $< ] && mcsema-reassemble $< $@
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

results/bitcoind%.errno: results/bitcoind%.elf
	$< --help >/dev/null 2>/dev/null;echo $$? > $@

results/bitcoind%.errno: results/bitcoind%.rewritten
	$< --help >/dev/null 2>/dev/null;echo $$? > $@

results/hello%.errno: results/hello%.rewritten
	$< >/dev/null 2>/dev/null;echo $$? > $@

results/hello%.errno: results/hello%.elf
	$< >/dev/null 2>/dev/null;echo $$? > $@

results/lighttpd%.errno: results/lighttpd%.rewritten
	$< -h >/dev/null 2>/dev/null;echo $$? > $@

results/lighttpd%.errno: results/lighttpd%.elf
	$< -h >/dev/null 2>/dev/null;echo $$? > $@

results/memcached%.errno: results/memcached%.rewritten
	$< -h >/dev/null 2>/dev/null;echo $$? > $@

results/memcached%.errno: results/memcached%.elf
	$< -h >/dev/null 2>/dev/null;echo $$? > $@

results/nginx%.errno: results/nginx%.rewritten
	$< -h >/dev/null 2>/dev/null;echo $$? > $@

results/nginx%.errno: results/nginx%.elf
	$< -h >/dev/null 2>/dev/null;echo $$? > $@

results/openssh%.errno: results/openssh%.rewritten
	$< -V >/dev/null 2>/dev/null;echo $$? > $@

results/openssh%.errno: results/openssh%.elf
	$< -V >/dev/null 2>/dev/null;echo $$? > $@

results/postfix%.errno: results/postfix%.rewritten
	script --return --quiet -c "$<" /dev/null |grep -q "open /etc/postfix/main.cf";echo $$? > $@

results/postfix%.errno: results/postfix%.elf
	script --return --quiet -c "$<" /dev/null |grep -q "open /etc/postfix/main.cf";echo $$? > $@

results/redis%.errno: results/redis%.rewritten
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/redis%.errno: results/redis%.elf
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/sqlite%.errno: results/sqlite%.rewritten
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/sqlite%.errno: results/sqlite%.elf
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/squid%.errno: results/squid%.rewritten
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/squid%.errno: results/squid%.elf
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/vim%.errno: results/vim%.rewritten
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/vim%.errno: results/vim%.elf
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/zip%.errno: results/zip%.rewritten
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/zip%.errno: results/zip%.elf
	$< --version >/dev/null 2>/dev/null;echo $$? > $@

results/%.ddisasm.afl: results/%.elf
	[ -f $< ] && /usr/bin/time -v -o $@.time -- ddisasm --ir results/$*.gtirb $<
	gtirb-pprinter results/$*.gtirb --syntax att --asm results/$*.afl.S
	afl-ins-as results/$*.afl.S $@ $(call libs,$<) $(call pie,$<)

results/%.afl: results/%.S
	[ -f $< ] && afl-ins-as $< $@ -- $(call libs,$(call base,$<)) $(call pie,$(call base,$<))
	echo $<|grep -q \\.strip\\. && strip -s $@ || echo "no need to strip"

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

subject_name = $(shell basename $(1)|sed 's/\..*$$//')

results/%.func: results/%
    # use either shell or python script
	(test -f ./subjects/$(call subject_name,$<).sh\
		&& ./subjects/$(call subject_name,$<).sh evaluate $<)\
		|| ./subjects/$(call subject_name,$<).py evaluate $<
	echo $$? > $@

########################################################################
# Maintenance
real-clean:
	rm results/*

.PRECIOUS: $(PRECIOUS_ELF) %.strip.elf %.nostrip.elf results/%.ddisasm.S results/%.retrowrite.S results/%.uroboros.S results/%.multiverse.S results/%.mctoll.ll results/%.mcsema.bc results/%.mcsema.bc results/%.rewritten
