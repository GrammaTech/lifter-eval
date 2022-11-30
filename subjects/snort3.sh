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
afl-args ... print arguments to use with afl-fuzz

EOF
    exit 1;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/snort3
prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=snort
binary_path=$prefix/bin/$binary_name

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
        ./configure --prefix=$prefix
    make
    make install

    cd $subject_dir/libdnet
    git clean -dfx
    autoreconf -f -i
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure --prefix=$prefix
    make
    make install

    # Ubuntu 16 "libhwloc-dev" has an issue when run in a docker container leading several functional tests to fail.
    # It is fixed in hwloc 1.11.3, see https://stackoverflow.com/questions/46138549/docker-openmpi-and-unexpected-end-of-proc-mounts-line.
    if grep "Ubuntu 16" /etc/os-release; then
        cd $subject_dir/hwloc
        git clean -dfx
        autoreconf -f -i
        CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
            ./configure --prefix=$prefix
        make
        make install
    fi

    cd $subject_dir/snort3
    git checkout -- .
    git apply $this_dir/snort3.patch
    git clean -dfx

    PKG_CONFIG_PATH=$prefix/lib/pkgconfig \
    CMAKE_EXE_LINKER_FLAGS="$LDFLAGS -Wl,-rpath=$prefix/lib" \
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure_cmake.sh --prefix=$prefix

    cd build
    make
    make install

    # needed for functional tests
    cd $subject_dir/extra
    git clean -dfx
    PKG_CONFIG_PATH=$prefix/lib/pkgconfig \
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure_cmake.sh --prefix=$prefix
    cd build
    make
    make install

    cd $save_dir
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Snort
}

function evaluate(){
    local target=$1
    cp $target $binary_path

    cd $subject_dir/demo

    git checkout -- .
    git apply $this_dir/snort3.demo.patch
    git clean -dfx

    SNORT3_DAQ_DIR=$prefix/lib/daq ./run_test.sh $prefix
    cd -
}

function smoke-args(){
    local target=$1
    echo "$target -V"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
