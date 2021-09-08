#!/bin/bash
#
# Control script for pidgin2.14.6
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
    local dirname=$(dirname $0)/pidgin-2.14.6/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    if [ ! -d $dirname ]; then
       tar -xf $(dirname $0)/pidgin-2.14.6.tar.bz2
    fi   

    cd $dirname 
    ./configure --disable-screensaver --disable-gtkspell --disable-gevolution --disable-vv --disable-idn --disable-meanwhile --disable-avahi --disable-dbus --disable-perl --disable-tcl --disable-nss --disable-gnutls
    make
    cp $dirname/pidgin/pidgin $target

}

function binaries(){
    echo pidgin/pidgin
}

function evaluate(){
    local dirname=$(dirname $0)/pidgin-2.14.6/pidgin
    cd $dirname
    ./pidgin --help
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
