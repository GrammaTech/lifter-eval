#!/bin/bash
#
# Control script for vlc.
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
subject_dir=$this_dir/vlc
prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=vlc
binary_path=$prefix/bin/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    CONFIGURE_OPTS="--prefix=$prefix"
    CONFIGURE_OPTS="$CONFIGURE_OPTS --disable-optimizations" # prevent from adding -O3
    if [[ $CFLAGS =~ "-m32" ]]; then
        PKG_CONFIG_PATH=/usr/lib/i386-linux-gnu/pkgconfig
        CONFIGURE_OPTS="$CONFIGURE_OPTS --build=i386-pc-linux-gnu --libdir=/usr/lib/i386-linux-gnu"
    fi

    if [[ $CC =~ "icx" ]]; then
        # current icx image finds "/opt/intel/oneapi/intelpython/latest/bin/protoc"
        # first and it does not work
        PROTOC=/usr/bin/protoc
    fi

    cd $subject_dir    

    git clean -dfx
    git checkout -- .
    git apply $this_dir/vlc.patch
    autoreconf -fi
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" PROTOC=$PROTOC PKG_CONFIG_PATH=$PKG_CONFIG_PATH\
        ./configure $CONFIGURE_OPTS
    make AM_DEFAULT_VERBOSITY=1
    make install
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    $(smoke-args $1) 2>&1 | grep VLC
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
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
