#!/bin/bash
#
# Control script for squid.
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
    exit 1;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/squid
binary_name=squid
binary_path=$subject_dir/src/$binary_name

function compile(){
    local target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    if [[ $CFLAGS =~ "-m32" ]]; then
        PKG_CONFIG_PATH=/usr/lib/i386-linux-gnu/pkgconfig
        CONFIGURE_ARCH_OPTS="--build=i386-pc-linux-gnu --libdir=/usr/lib/i386-linux-gnu --with-ltdl-lib=/usr/lib/i386-linux-gnu --with-ltdl-include=/usr/include"
    fi

    cd $subject_dir
    git clean -dfx
    git checkout -- .
    git apply $this_dir/squid.patch

    PKG_CONFIG_PATH=$PKG_CONFIG_PATH ./bootstrap.sh
    PKG_CONFIG_PATH=$PKG_CONFIG_PATH CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./configure --prefix=/usr/local/squid --disable-strict-error-checking \
        $CONFIGURE_ARCH_OPTS
    make all
    make install
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Squid
}

function smoke-args(){
    local target=$1
    echo "$target --version"
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    make check
    cd -
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) echo $2;;
    *) help;;
esac
