#!/bin/bash
#
# Control script for libreoffice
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
    local dirname=$(dirname $0)/libreoffice/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    #apt-get install -y autoconf automake libtool m4 libpcre3-dev pkg-config
    cd $dirname
    ./autogen.sh
    make
    cp $dirname/instdir/program/soffice $target
}

function binaries(){
    echo instdir/program/soffice
}

function evaluate(){
    local dirname=$(dirname $0)/libreoffice/
    cd $dirname
    make check
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
