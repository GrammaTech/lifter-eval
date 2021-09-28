#!/bin/bash
#
# Control script for lightpd1.4.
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
subject_dir=$this_dir/lighttpd1.4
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

function evaluate(){
    local target=$1
    $target --version | grep lighttpd
    # These test fail on Ununtu 16
    # local dirname=$(dirname $0)/lighttpd1.4/
    # cd $dirname
    # make check
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    *) help;;
esac
