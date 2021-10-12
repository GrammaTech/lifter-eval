#!/bin/bash
#
# Control script for unrealircd.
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
subject_dir=$this_dir/unrealircd
binary_name=ircd
binary_path=$subject_dir/src/$binary_name

function compile(){
    target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}
    
    cd $subject_dir
    git clean -dfx

    # Remove the check for building under root (assuming we are in docker)
    git checkout Config 
    git apply $this_dir/unrealircd.patch
    
    # Use these settings to avoid user interaction
    cp $this_dir/unrealircd.config.settings $subject_dir/config.settings
    ./Config -quick
    
    make
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    target=$1
    $target -v 2>&1 | grep "UnrealIRCd"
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
    *) help;;
esac
