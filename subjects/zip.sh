#!/bin/bash
#
# Control script for zip.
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
    local dirname=$(dirname $0)/zip30/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    # Save the original version of configure and Makefile
    mv unix/configure unix/configure.bak
    mv unix/Makefile unix/Makefile.bak
    # Copy modifed ones
    cp ../zip30-build/configure unix/configure
    cp ../zip30-build/Makefile unix/Makefile
    make -f unix/Makefile clean
    make -f unix/Makefile generic
    # Restore the original version of configure and Makefile
    mv unix/configure.bak unix/configure
    mv unix/Makefile.bak unix/Makefile
    cd -
    cp $dirname/zip $target
}

function binaries(){
    echo zip
}

function evaluate(){
    local dirname=$(dirname $0)/zip30/
    $dirname/zip --version || return 1
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
