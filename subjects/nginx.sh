#!/bin/bash
#
# Control script for nginx.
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
subject_dir=$this_dir/nginx
binary_name=nginx
binary_path=$subject_dir/objs/$binary_name

function compile(){
    local target=$1
    local dirname=$(dirname $0)/nginx/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    ./auto/configure "--with-ld-opt=$LDFLAGS"
    make
    cd -
    cp $binary_path $target
}

function binaries(){
    echo objs/nginx
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "nginx version"
}

function evaluate(){
    # Currently multiple tests fail
    local target=$1
    cp $target $binary_path
    cd $this_dir/nginx-tests
    prove $(cat $this_dir/nginx.tests.txt)
    cd -
}

function smoke-args(){
    local target=$1
    echo "$target -V"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
