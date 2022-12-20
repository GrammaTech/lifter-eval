#!/bin/bash
#
# Control script for zip.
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
subject_dir=$this_dir/zip
zip_test_repo=$this_dir/zip-tests
binary_name=zip
binary_path=$subject_dir/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir
    git clean -dfx

    # Unfortunately, the configuration and build scripts contain hard-coded info about a compiler and build flag. So we need to use modified versions of the scripts
    # This folder contains modified scripts that are used by the zip.sh script to build the target program with selected compiler.
    git checkout -- .
    git apply --directory=subjects/zip $this_dir/zip.patch

    make -f unix/Makefile generic
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Zip
}

function evaluate(){
    local target=$1
    cp $target $binary_path

    cd $zip_test_repo
    git checkout -- .
    git apply $this_dir/zip-tests.patch
    git clean -dfx

    ./tests.sh --zip $binary_path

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
