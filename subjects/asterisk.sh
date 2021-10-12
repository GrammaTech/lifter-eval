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

EOF
    exit 0;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/asterisk
binary_name=asterisk
binary_path=$subject_dir/main/$binary_name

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
        ./configure NOISY_BUILD=yes
    MAIN_PIE_CFLAGS=$MAIN_PIE_CFLAGS MAIN_PIE_LDFLAGS=$MAIN_PIE_LDFLAGS\
        AST_ICX_BLOCKS_LIBS=$AST_ICX_BLOCKS_LIBS\
        make
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    target=$1
    LD_LIBRARY_PATH=$subject_dir/main:$LD_LIBRARY_PATH $target -V | grep Asterisk
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    *) help;;
esac
