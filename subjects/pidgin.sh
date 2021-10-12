#!/bin/bash
#
# Control script for pidgin2.14.6
#
set -ex

function help(){
    cat <<EOF
Driver script supporting the following commands:

compile .... build the subject
binaries ... print the names of the subject binaries
evaluate ... evaluate functionality (run functional tests), exiting 0 on success
smoke-test . run smoke test (trivial)

EOF
    exit 0;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/pidgin
binary_name=pidgin
binary_path=$subject_dir/pidgin/.libs/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir 
    git clean -dfx
    autoreconf -fi
    ./configure --disable-gstreamer --disable-screensaver --disable-gtkspell --disable-gevolution --disable-vv --disable-idn --disable-meanwhile --disable-avahi --disable-dbus --disable-perl --disable-tcl --disable-nss --disable-gnutls
    make AM_DEFAULT_VERBOSITY=1
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    local target=$1
    LD_LIBRARY_PATH=$subject_dir/libpurple/.libs:$LD_LIBRARY_PATH \
        $target --version | grep Pidgin
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    *) help;;
esac
