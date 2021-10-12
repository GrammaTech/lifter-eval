#!/bin/bash
#
# Control script for libzmq.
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
subject_dir=$this_dir/libzmq
binary_name=libzmq.so.5.2.5
binary_path=$subject_dir/src/.libs/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir    
    git clean -dfx
    ./autogen.sh
    CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS\
        ./configure
    make AM_DEFAULT_VERBOSITY=1
    make check
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    # first test that uses libzmq .so
    target=$1
    cp $target $binary_path
    $subject_dir/tests/test_abstract_ipc
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    make check-TESTS
    cd -
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    *) help;;
esac
