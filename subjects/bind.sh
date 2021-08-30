#!/bin/bash
#
# Control script for bind.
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
subject_dir=$this_dir/bind
binary_name=named
binary_path=$subject_dir/bin/named/.libs/$binary_name

function compile(){
    target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir    

    # Patch to support custom CFLAGS/LDFLAGS
    #git checkout -- Makefile && git apply $this_dir/dnsmasq.patch

    autoreconf -fi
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
    $target -v | grep BIND
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    *) help;;
esac
