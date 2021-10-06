#!/bin/bash
#
# Control script for redis.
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
subject_dir=$this_dir/redis
binary_path=$subject_dir/src/redis-server

function compile(){
    local target=$1
    local dirname=$(dirname $0)/redis/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname
    git clean -dfx
    make MALLOC=libc
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function evaluate(){
    #local dirname=$(dirname $0)/redis/
    #cd $dirname
    #make test
    target=$1
    $target --version | grep Redis
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    *) help;;
esac
