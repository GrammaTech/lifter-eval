#!/bin/bash
#
# Control script for "leafnode".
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
subject_dir=$this_dir/leafnode
binary_name=leafnode
binary_path=$subject_dir/$binary_name

function compile(){
    target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git clean -dfx
    ./configure
    make
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function evaluate(){
    target=$1
    $target --version | grep "503 Unable to read configuration"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    *) help;;
esac
