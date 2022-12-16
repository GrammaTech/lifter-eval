#!/bin/bash
#
# Control script for mosh.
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
subject_dir=$this_dir/mosh
binary_name=mosh-server
prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_path=$prefix/bin/$binary_name

function compile(){
    target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    confgure_options="--prefix=$prefix"
    if [[ $LDFLAGS =~ "-no-pie" ]]; then
        confgure_options="$confgure_options --enable-hardening=no"
        # leave "no-pie" flags as is, "confgure" does not add them
    else
        confgure_options="$confgure_options --enable-hardening=yes"
        # these flags will be added by "configure", remove them
        LDFLAGS=${LDFLAGS//"-pie"}
        CFLAGS=${CFLAGS//"-fpie"}
    fi

    if [[ $CC =~ "icx" ]]; then
        # current icx image finds "/opt/intel/oneapi/intelpython/latest/bin/protoc"
        # first and it does not work
        PROTOC=/usr/bin/protoc
    fi

    cd $subject_dir
    git clean -dfx
    ./autogen.sh
    CXX=${cpp_compiler[$CC]} CXXFLAGS=$CFLAGS PROTOC=$PROTOC\
        ./configure $confgure_options
    make AM_DEFAULT_VERBOSITY=1
    make install
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "mosh-server"
}

function evaluate(){
    local target=$1
    local tested_binary=$subject_dir/src/frontend/$binary_name
    cp $target $tested_binary
    cd $subject_dir
    make check
    cd -

    if ! diff -q $target $tested_binary; then
        echo "the target has been modified (rebuilt?) while running the test suite"
        return 1
    fi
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
