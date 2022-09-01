#!/bin/bash
#
# Control script for dijkstra_openmp.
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
subject_dir=$this_dir/dijkstra_openmp
prefix=$subject_dir/inst-path-long-enough-for-patchelf
build_dir=$subject_dir/build
binary_name=dijkstra_openmp
binary_path=$subject_dir/$binary_name

function compile(){
    local target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx" ["gfortran"]="gfortran")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    save_cwd=$(pwd)
    cd $subject_dir
    $CC -fopenmp -o $binary_name $CFLAGS dijkstra_openmp.f90
    #cp $binary_name $prefix
    cd $save_cwd
    cp $binary_path $target

}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    export OMP_NUM_THREADS=1
    $(smoke-args $1) | grep DIJKSTRA
}

function evaluate(){
    local target=$1
    #cp $target $binary_path
    save_cwd=$(pwd)
    export OMP_NUM_THREADS=1
    $target > $subject_dir/test_output.txt
    export OMP_NUM_THREADS=2
    $target >> $subject_dir/test_output.txt
    export OMP_NUM_THREADS=4
    $target >> $subject_dir/test_output.txt
    diff $subject_dir/test_output.txt $subject_dir/dijkstra_openmp_output.txt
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
