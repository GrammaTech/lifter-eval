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
    cd $dirname
    echo TODO: respect CC=$CC and CFLAGS=$CFLAGS
    ./configure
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
