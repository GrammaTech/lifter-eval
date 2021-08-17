#!/bin/bash
#
# Control script for hello world.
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
    local dirname=$(dirname $0)/hello/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    $CC $CFLAGS $LDFLAGS $dirname/hello.c -o $dirname/hello
    cp $dirname/hello $target
}

function binaries(){
    echo hello
}

function evaluate(){
    local dirname=$(dirname $0)/hello/
    cd $dirname
    ./hello|grep -q "Hello World!"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
