#!/bin/bash
#
# Control script for nginx.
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
    local dirname=$(dirname $0)/nginx/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    ./auto/configure
    sed -i "s/^CC.*\$/CC = $CC/" objs/Makefile
    sed -i "s/^CFLAGS.*\$/CFLAGS = -pipe  -O -Wall -Wextra -Wpointer-arith -Wconditional-uninitialized -Wno-unused-parameter -Wno-deprecated-declarations -g -D_GNU_SOURCE $CFLAGS/" objs/Makefile
    if (echo "$CFLAGS"|grep -q "fpie");then
        sed -i 's/^CPP.*$/CPP = $(CC) -E -fpie/' objs/Makefile
        sed -i 's/^LINK.*$/LINK = \$(CC) -pie/' objs/Makefile
    else
        sed -i "/^CPP.*$/CPP = $(CC) -E -fnopie/" objs/Makefile
        sed -i "/^LINK.*$/LINK = $(CC) -nopie/" objs/Makefile
    fi
    make
    cd -
    cp $dirname/objs/nginx $target
}

function binaries(){
    echo objs/nginx
}

function evaluate(){
    local dirname=$(dirname $0)/nginx-tests/
    cd $dirname
    prove .
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
