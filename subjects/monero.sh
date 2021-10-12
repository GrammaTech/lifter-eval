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

EOF
    exit 0;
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
    target=$1
    $target --version | grep Monero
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
