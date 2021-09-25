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
evaluate ... evaluate functionality exiting 0 on success

EOF
    exit 0;
}

function compile(){
    local target=$1
    local dirname=$(dirname $0)/openssh/

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $dirname/
    make clean
    autoreconf
    ./configure
    # make uses $CC and $CFLAGS to select compiler and set flag when building the programs
    make
    cd -
    cp $dirname/ssh $target
}

function binaries(){
    echo ssh
    # There are number of other programs generated. They are commented below.
    #echo sshd
    #echo ssh-keygen
    #echo ssh-agent
    #echo scp
    #echo sftp
    #echo ssh-keyscan
    #echo sftp-server
}

function evaluate(){
    target=$1
    $target 2>&1 | grep ssh

    #local dirname=$(dirname $0)/openssh/
    # Test commands for other programs are the same
    #$dirname/sshd -v || return 1
    #$dirname/ssh-keygen -v || return 1
    #$dirname/ssh-agent -v || return 1
    #$dirname/scp -v || return 1
    #$dirname/sftp -v || return 1
    #$dirname/ssh-keyscan -v || return 1
    #$dirname/sftp-server -v || return 1

    # 'make tests' does not work for some compilation flags combinations
    # cd $dirname/
    # make tests 
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    *) help;;
esac
