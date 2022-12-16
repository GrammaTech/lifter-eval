#!/bin/bash
#
# Control script for asterisk.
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
subject_dir=$this_dir/asterisk
subject_prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=asterisk
binary_path=$subject_prefix/sbin/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    if [[ $CFLAGS =~ "-fno-pie" ]]; then
        LDFLAGS=${LDFLAGS//"-no-pie"}
        LDFLAGS=${LDFLAGS//"-nopie"}
        CFLAGS=${CFLAGS//"-fno-pie"}
        MAIN_PIE_LDFLAGS=-no-pie
        MAIN_PIE_CFLAGS=-fno-pie
    else
        LDFLAGS=${LDFLAGS//"-pie"}
        CFLAGS=${CFLAGS//"-fpie"}
        MAIN_PIE_LDFLAGS=-pie
        MAIN_PIE_CFLAGS=-fpie
    fi

    if [[ $CC =~ "icx" ]]; then
        AST_ICX_BLOCKS_LIBS="-lBlocksRuntime"
    fi

    cd $subject_dir    
    git checkout -- .
    git apply $this_dir/asterisk.patch
    git clean -dfx
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS"\
        ./configure --prefix=$subject_prefix NOISY_BUILD=yes
    MAIN_PIE_CFLAGS=$MAIN_PIE_CFLAGS MAIN_PIE_LDFLAGS=$MAIN_PIE_LDFLAGS\
        AST_ICX_BLOCKS_LIBS=$AST_ICX_BLOCKS_LIBS\
        make
    make install
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Asterisk
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args(){
    local target=$1
    echo "$target -V"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
