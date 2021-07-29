#!/bin/bash
#
# Control script for memcached.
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
    local dirname=$(dirname $0)/memcached/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname
    ./autogen.sh
    ./configure --prefix=/usr/local/memcached
    make 
    make install
    cd -
    cp $dirname/memcached $target
}

function binaries(){
    echo memcached/
}

function evaluate(){
    local dirname=$(dirname $0)/memcached/
    cd $dirname
    make test
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
