#!/bin/bash
#
# Control script for unrealircd.
#
set -ex

function help(){
    cat <<EOF
Driver script supporting the following commands:

compile .... build the subject
binaries ... print the names of the subject binaries
evaluate ... evaluate functionality (run functional tests), exiting 0 on success
smoke-test . run smoke test (trivial)
afl-args ... print arguments to use with afl-fuzz

EOF
    exit 1;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/unrealircd
unrealircd_test_repo=$this_dir/unrealircd-tests
inst_dir=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=unrealircd
binary_path=$inst_dir/bin/$binary_name
binary_modules_dir=$inst_dir/modules

function compile(){
    target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git checkout -- .
    git apply $this_dir/unrealircd.patch
    git clean -dfx

    # required for functional tests
    cp -av $unrealircd_test_repo/serverconfig/unrealircd/modules/*.c $subject_dir/src/modules/third/

    # Use these settings to avoid user interaction
    cp $this_dir/unrealircd.config.settings $subject_dir/config.settings
    ./Config -quick

    make
    make pem # generate certificate files, used by functional tests
    make install
    cd -

    cp $binary_path $target

    modules_deps_dir=$(_modules_deps_dir $target)
    mkdir -p $modules_deps_dir
    cp -r $binary_modules_dir/* $modules_deps_dir
}

function _modules_deps_dir(){
    local target=$1
    echo $(echo $target | sed -E 's/.gcc.*/.gcc.deps/;s/.clang.*/.clang.deps/;s/.ollvm.*/.ollvm.deps/;s/.icx.*/.icx.deps/')/modules
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "UnrealIRCd"
}

function evaluate(){
    local target=$1
    cp $target $binary_path

    modules_deps_dir=$(_modules_deps_dir $target)
    cp -r $modules_deps_dir/* $binary_modules_dir

    chown $(id -u -n):$(id -g -n) $unrealircd_test_repo
    git -C $unrealircd_test_repo checkout -- .
    git -C $unrealircd_test_repo apply $this_dir/unrealircd-tests.patch
    git -C $unrealircd_test_repo clean -dfx

    unrealircd_test_dir=/home/unrealircd/unrealircd
    test -L $unrealircd_test_dir || ln -s $inst_dir $unrealircd_test_dir
    chown -R unrealircd:unrealircd $unrealircd_test_repo/* $inst_dir $subject_dir/src/modules/third
    chown unrealircd:unrealircd $unrealircd_test_repo
    su - unrealircd bash -c "cd $this_dir/unrealircd-tests && ./run -services none"
}

function smoke-args(){
    local target=$1
    echo "$target -v"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
