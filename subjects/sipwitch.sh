#!/bin/bash
#
# Control script for "sipwitch".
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
subject_dir=$this_dir/sipwitch
binary_name=sipw
binary_path=$subject_dir/server/.libs/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git clean -dfx
    ./autogen.sh
    CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS \
        ./configure
    make
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    target=$1
    LD_LIBRARY_PATH=$subject_dir/common/.libs:$LD_LIBRARY_PATH:/usr/local/lib \
        $target --version | grep "SIP Witch"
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
