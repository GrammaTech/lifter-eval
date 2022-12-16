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
afl-args ... print arguments to use with afl-fuzz

EOF
    exit 1;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/pidgin
subject_prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=pidgin
binary_path=$subject_prefix/bin/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir 
    git clean -dfx
    autoreconf -fi
    ./configure --prefix=$subject_prefix \
        --disable-gstreamer --disable-screensaver --disable-gtkspell \
        --disable-gevolution --disable-vv --disable-idn --disable-meanwhile \
        --disable-avahi --disable-dbus --disable-perl --disable-tcl \
        --disable-nss --disable-gnutls
    make AM_DEFAULT_VERBOSITY=1
    make install
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Pidgin
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args(){
    local target=$1
    echo "$target --version"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
