#!/bin/bash
#
# Control script for vim.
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
subject_dir=$this_dir/vim
subject_prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=vim
binary_path=$subject_prefix/bin/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git clean -dfx
    git checkout -- .
    git apply $this_dir/vim.patch

    # does not build on Ubuntu 16 with installed (older?) `libsodium`
    ./configure --disable-gui --disable-libsodium --prefix=$subject_prefix
    # make uses $CC and $CFLAGS to select compiler and set flag when building the vim
    make
    make install
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q VIM
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir/src/testdir
    make VIMPROG=$binary_path SCRIPTSOURCE=../../runtime
    cd -
}

function smoke-args(){
    local target=$1
    echo "$target --version"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
