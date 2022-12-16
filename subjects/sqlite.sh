#!/bin/bash
#
# Control script for sqlite.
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
subject_dir=$this_dir/sqlite
binary_path=$subject_dir/sqlite3

function compile(){
    local target=$1
    local dirname=$(dirname $0)/sqlite/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir

    # Patch to support nopie option
    git checkout -- .
    git apply $this_dir/sqlite.patch

    git clean -dfx
    
    ./configure
    make sqlite3.c
    $CC $CFLAGS shell.c sqlite3.c $LDFLAGS -lpthread -ldl -lm -o sqlite3
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q SQLite
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    make test
    cd -
}

function smoke-args(){
    local target=$1
    echo "$target --help"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
