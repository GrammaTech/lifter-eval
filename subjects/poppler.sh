#!/bin/bash
#
# Control script for poppler.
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
subject_dir=$this_dir/poppler
poppler_test_dir=$this_dir/poppler_test
build_dir=$subject_dir/build
binary_name=libpoppler.so.112.0.0
binary_path=$build_dir/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}
    
    save_cwd=$(pwd)
    cd $subject_dir
    git clean -dfx

    mkdir -p $build_dir
    cd $build_dir

    # Passing CFLAGS/LDFLAGS directly causes "configure" errors:
    # remove pie-related flags, currently we are building .so library anyway.
    if [[ $CFLAGS =~ "-fno-pie" ]]; then
        LDFLAGS=${LDFLAGS//"-no-pie"}
        LDFLAGS=${LDFLAGS//"-nopie"}
        CFLAGS=${CFLAGS//"-fno-pie"}
    else
        LDFLAGS=${LDFLAGS//"-pie"}
        CFLAGS=${CFLAGS//"-fpie"}
    fi

    CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS\
        cmake -DTESTDATADIR=$poppler_test_dir\
              -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON ..
    make
    cd $save_cwd

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    # $build_dir contains the libpoppler library needed by perf-test
    export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$build_dir
    script --command "$(smoke-args $1)" /dev/stderr | grep -q pdftest
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $build_dir
    make test
    cd -
}

function smoke-args(){
    local target=$1
    cp $target $binary_path
    echo "$build_dir/test/perf-test"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
