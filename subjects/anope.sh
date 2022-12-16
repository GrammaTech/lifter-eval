#!/bin/bash
#
# Control script for anope.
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
subject_dir=$this_dir/anope
binary_name=anopesmtp
binary_path=$subject_dir/build/src/tools/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    save_cwd=$(pwd)
    cd $subject_dir
    git checkout -- .
    git apply $this_dir/anope.patch
    git clean -dfx

    echo -e '\n\n\n\n\n\n\n\n-DCMAKE_BUILD_TYPE:STRING=None -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON'\
        | CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS ./Config -nocache -nointro
    cd build
    make $binary_name

    cd $save_cwd

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --return --command "$(smoke-args $1)" /dev/stderr << EOF
From: from@anope_test
To: to@anope_test

Hello
EOF
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args(){
    local target=$1
    echo "$target 127.0.0.1"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
