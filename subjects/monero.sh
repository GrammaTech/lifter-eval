#!/bin/bash
#
# Control script for "monero".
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
subject_dir=$this_dir/monero
binary_name=monerod
binary_path=$subject_dir/build/release/bin/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git checkout -- .
    git apply $this_dir/monero.patch
    git clean -dfx
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS"\
        make
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Monero
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    python3 tests/functional_tests/functional_tests_rpc.py /usr/bin/python3 tests/functional_tests build/release all
    cd -
}

function smoke-args(){
    local target=$1
    echo "$target --version"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
