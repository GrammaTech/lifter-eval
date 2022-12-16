#!/bin/bash
#
# Control script for bitcoin.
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
subject_dir=$this_dir/bitcoin
binary_name=bitcoind
binary_path=$subject_dir/src/$binary_name

function compile(){
    local target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git clean -dfx
    ./autogen.sh
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure --disable-wallet
    make src/$binary_name CC=$CC CFLAGS="$CFLAGS" AM_DEFAULT_VERBOSITY=1
    make src/bitcoin-cli CC=$CC CFLAGS="$CFLAGS" AM_DEFAULT_VERBOSITY=1 # needed for functional tests
    cd -
    cp $binary_path $target
}

function binaries(){
    echo src/bitcoind
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Bitcoin
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    test/functional/test_runner.py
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
