#!/bin/bash
#
# Control script for filezilla.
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
subject_dir=$this_dir/filezilla
prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=filezilla
binary_path=$prefix/bin/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    if [[ $CFLAGS =~ "-m32" ]]; then
        PKG_CONFIG_PATH=/usr/lib/i386-linux-gnu/pkgconfig
        CONFIGURE_ARCH_OPTS=--build=i386-pc-linux-gnu
    fi

    save_cwd=$(pwd)
    cd $subject_dir
    git clean -dfx
    
    cd libfilezilla
    PKG_CONFIG_PATH=$PKG_CONFIG_PATH CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS \
        ./configure --prefix=$prefix $CONFIGURE_ARCH_OPTS
    make install
    cd ..
    
    PKG_CONFIG_PATH=$prefix/lib/pkgconfig \
    CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS\
        ./configure --prefix=$prefix --with-pugixml=builtin $CONFIGURE_ARCH_OPTS
    make install
    cd $save_cwd

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    target=$1
    script --command "$(smoke-args $target)" /dev/stderr | grep -q FileZilla
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args() {
    echo "xvfb-run $1 -v"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) echo "running with afl-fuzz is not supported" >&2 && false;;
    *) help;;
esac
