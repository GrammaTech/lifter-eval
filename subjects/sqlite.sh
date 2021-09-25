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
evaluate ... evaluate functionality exiting 0 on success

EOF
    exit 0;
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

function evaluate(){
    # local dirname=$(dirname $0)/sqlite/
    # cd $dirname
    # make test
    target=$1
    $target --help 2>&1 | grep SQLite
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    *) help;;
esac
