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

EOF
    exit 0;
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
    target=$1
    $target -V 2>&1 | grep nginx
}

function evaluate(){
    # Currently multiple tests fail
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    prove .
    cd -
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    *) help;;
esac
