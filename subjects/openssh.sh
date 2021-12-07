#!/bin/bash
#
# Control script for openssh.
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
subject_dir=$this_dir/openssh
binary_name=ssh
binary_path=$subject_dir/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git clean -dfx
    autoreconf
    ./configure
    # make uses $CC and $CFLAGS to select compiler and set flag when building the programs
    make
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
    # There are number of other programs generated. They are commented below.
    #echo sshd
    #echo ssh-keygen
    #echo ssh-agent
    #echo scp
    #echo sftp
    #echo ssh-keyscan
    #echo sftp-server
}

function smoke-test(){
    $(smoke-args $1) 2>&1 | grep ssh

    #local dirname=$(dirname $0)/openssh/
    # Test commands for other programs are the same
    #$dirname/sshd -v || return 1
    #$dirname/ssh-keygen -v || return 1
    #$dirname/ssh-agent -v || return 1
    #$dirname/scp -v || return 1
    #$dirname/sftp -v || return 1
    #$dirname/ssh-keyscan -v || return 1
    #$dirname/sftp-server -v || return 1
}

function evaluate(){
    # 'make tests' does not work for some compilation flags combinations
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    make tests 
    cd -
}

function smoke-args(){
    local target=$1
    echo "$target"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
