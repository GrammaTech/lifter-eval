#!/bin/bash
#
# Control script for mysql.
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
    local dirname=$(dirname $0)/mysql-server/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname
    mkdir bld
    cd bld
    cmake ..
    make
    make install
    cp $dirname/bld/bin/mysqld $target
}

function binaries(){
    echo /bld/bin/mysqld
}

function evaluate(){
    local dirname=$(dirname $0)/mysql-server/bld
    cd $dirname
    make test
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
