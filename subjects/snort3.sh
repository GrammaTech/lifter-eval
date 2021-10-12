#!/bin/bash
#
# Control script for "snort3".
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
subject_dir=$this_dir/snort3
binary_name=snort
binary_path=$subject_dir/snort3/build/src/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    save_dir=$(pwd)
    cd $subject_dir/libdaq
    git clean -dfx
    autoreconf -f -i
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure
    make
    make install

    cd $subject_dir/libdnet
    git clean -dfx
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure
    make
    make install

    cd $subject_dir/snort3
    git checkout -- .
    git apply $this_dir/snort3.patch
    git clean -dfx
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure_cmake.sh
    cd build
    make
    cd $save_dir

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    target=$1
    LD_LIBRARY_PATH=$subject_dir/libdaq/api/.libs:$subject_dir/libdnet/src/.libs:$LD_LIBRARY_PATH \
        $target -V | grep Snort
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
