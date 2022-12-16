#!/bin/bash
#
# Control script for memcached.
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
subject_dir=$this_dir/memcached
binary_name=memcached
binary_path=$subject_dir/$binary_name

function compile(){
    local target=$1
    #local dirname=$(dirname $0)/memcached/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git checkout -- .
    git apply $this_dir/memcached.patch
    git clean -dfx
    ./autogen.sh
    ./configure --prefix=/usr/local/memcached
    make
    make install
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "memcached [0-9]"
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    prove t/
    cd -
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
