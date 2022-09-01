#!/bin/bash
#
# Control script for wordsnake.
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
subject_dir=$this_dir/wordsnake
prefix=$subject_dir/inst-path-long-enough-for-patchelf
build_dir=$subject_dir/build
binary_name=wordsnake
binary_path=$subject_dir/$binary_name

function compile(){
    local target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx" ["gfortran"]="gfortran")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    save_cwd=$(pwd)
    cd $subject_dir
    $CC -o $binary_name $CFLAGS wordsnake.f90
    
    #cp $binary_name $prefix
    cd $save_cwd
    cp $binary_path $target

}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    cmd=$(smoke-args $1)
    echo $cmd | grep WORDSNAKE
}

function evaluate(){
    local target=$1
    #cp $target $binary_path
    echo -e "wordsnake_input.txt\n" | $target > $subject_dir/test_output.txt
    diff $subject_dir/test_output.txt $subject_dir/wordsnake_output.txt
}

function smoke-args(){
    local target=$1
    echo -e "$subject_dir/wordsnake_input.txt\n" | $target
}

function afl-run() {
    local target=$1
    echo "$target <<< $(echo -e \"$subject_dir/wordsnake_input.txt\")"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) afl-run $2;;
    *) help;;
esac
