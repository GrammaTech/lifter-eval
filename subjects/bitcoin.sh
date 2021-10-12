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

EOF
    exit 0;
}

function compile(){
    local target=$1
    local dirname=$(dirname $0)/bitcoin/

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    git clean -dfx
    ./autogen.sh
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure --disable-wallet
    make src/bitcoind CC=$CC CFLAGS="$CFLAGS" AM_DEFAULT_VERBOSITY=1
    cd -
    cp $dirname/src/bitcoind $target
}

function binaries(){
    echo src/bitcoind
}

function smoke-test(){
    target=$1
    $target --version | grep Bitcoin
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
