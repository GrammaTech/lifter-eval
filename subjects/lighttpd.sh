#!/bin/bash
#
# Control script for lightpd.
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
subject_dir=$this_dir/lighttpd
binary_name=lighttpd
binary_path=$subject_dir/src/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    #apt-get install -y autoconf automake libtool m4 libpcre3-dev pkg-config
    cd $subject_dir
    git clean -dfx
    ./autogen.sh
    ./configure -C --prefix=/usr/local
    make
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "a light and fast webserver"
}

function evaluate(){
    # These test fail on Ununtu 16
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    make check
    cd -

    if ! diff -q $target $binary_path; then
        echo "the target has been modified (rebuilt?) while running the test suite"
        return 1
    fi
}

function smoke-args(){
    local target=$1
    echo "$target -v"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
