#!/bin/bash
#
# Control script for sqlite.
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
    local dirname=$(dirname $0)/sqlite/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname
    ./configure
    make sqlite3.c
    $CC $CFLAGS shell.c sqlite3.c -lpthread -ldl -lm -o sqlite3
    cd -
    cp $(binaries|sed "s|^|$dirname|"|tr '\n' ' ') $target
}

function binaries(){
    echo sqlite3
}

function evaluate(){
    local dirname=$(dirname $0)/sqlite/
    cd $dirname
    make test
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
