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
    local dirname=$(dirname $0)/vim/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    make distclean
    ./configure --disable-gui
    # make uses $CC and $CFLAGS to select compiler and set flag when building the vim
    make
    cd -
    cp $dirname/src/vim $target
}

function binaries(){
    echo src/vim
}

function evaluate(){
    local dirname=$(dirname $0)/vim/
    $dirname/src/vim --version || return 1
    cd $dirname/
    make test
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
