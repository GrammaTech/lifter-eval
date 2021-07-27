#!/bin/bash
#
# Control script for squid.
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
    local dirname=$(dirname $0)/squid/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname
    ./bootstrap.sh
    ./configure --prefix=/usr/local/squid
    make all
    make install
    #cd -
    #cp $dirname/src/lighttpd $target
}

function binaries(){
    echo src/squid
}

function evaluate(){
    local dirname=$(dirname $0)/squid/
    cd $dirname
    make check
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
