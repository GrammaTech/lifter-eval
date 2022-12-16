#!/bin/bash
#
# Control script for hello world.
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
subject_dir=$this_dir/hello
binary_name=hello
binary_path=$subject_dir/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    $CC $CFLAGS $LDFLAGS $subject_dir/hello.c -o $subject_dir/hello
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    local target=$1
    script --command "$target" /dev/stderr | grep -q "Hello World!"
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
    afl-args) echo $2;;
    *) help;;
esac
