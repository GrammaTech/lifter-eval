#!/bin/bash
#
# Control script for bitcoind.
#

function help(){
    cat <<EOF
Driver script supporting the following commands:

compile .... build the subject
binaries ... print the names of the subject binaries
evaluate ... evaluate functionality exiting 0 on success

EOF
    exit 0;
}

function compile(){
    local target=$1
    local dirname=$(dirname $0)/bitcoin/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    git clean -dfx
    if ! [ -f Makefile ];then
        ./autogen.sh
        ./configure --disable-wallet
    fi
    find . -name "Makefile" -exec sed 's/-Qunused-arguments //' -i {} \+
    find . -name "Makefile" -exec sed "s/^CFLAGS =/CFLAGS = $CFLAGS/" -i {} \+
    find . -name "Makefile" -exec sed "s/^LDFLAGS =/LDFLAGS = $LDFLAGS/" -i {} \+
    find . -name "Makefile" -exec sed "s/^CC =/CC = $CC/" -i {} \+
    touch config.status
    make src/bitcoind CC=$CC CFLAGS="$CFLAGS"
    cd -
    cp $dirname/src/bitcoind $target
}

function binaries(){
    echo src/bitcoind
}

function evaluate(){
    local dirname=$(dirname $0)/bitcoin/
    $dirname/src/bitcoind --version || return 1
    $dirname/src/bench/bench_bitcoin
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
