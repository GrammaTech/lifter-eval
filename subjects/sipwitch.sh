#!/bin/bash
#
# Control script for "sipwitch".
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
subject_dir=$this_dir/sipwitch
prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_name=sipw
binary_path=$prefix/sbin/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    # workaround "-fla/-sub option: may only occur zero or one times!"
    DEP_CFLAGS=${CFLAGS//"-mllvm -fla"}
    DEP_CFLAGS=${DEP_CFLAGS//"-mllvm -sub"}

    save_cwd=$(pwd)
    cd $subject_dir
    git clean -dfx

    wget -O - http://ftp.gnu.org/gnu/osip/libosip2-4.1.0.tar.gz | tar -xz
    cd libosip2-4.1.0
    ./autogen.sh
    CFLAGS=$DEP_CFLAGS \
        ./configure --prefix=$prefix \
                    --disable-debug # workaround compilation failure with "-Ofast"
    make
    make install
    cd $subject_dir

    wget -O - http://download.savannah.nongnu.org/releases/exosip/libeXosip2-4.1.0.tar.gz | tar -xz
    cd libeXosip2-4.1.0
    ./autogen.sh
    CFLAGS=$DEP_CFLAGS \
        ./configure --prefix=$prefix --enable-openssl=no \
                    --disable-debug # workaround compilation failure with "-Ofast"
    make
    make install
    cd $subject_dir

    # libeXosip2 does not have PKG_CONFIG
    CFLAGS="$CFLAGS -I$(pwd)/inst-path-long-enough-for-patchelf/include"

    ./autogen.sh
    PKG_CONFIG_PATH=$prefix/lib/pkgconfig \
    CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS \
        ./configure --prefix=$prefix
    make
    make install
    
    cd $save_cwd
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "SIP Witch"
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
