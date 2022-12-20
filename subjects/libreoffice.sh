#!/bin/bash
#
# Control script for libreoffice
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
subject_dir=$this_dir/libreoffice
binary_name=libsofficeapp.so
program_dir=$subject_dir/instdir/program
binary_path=$program_dir/$binary_name

function compile(){
    local target=$1
    local dirname=$(dirname $0)/libreoffice/

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    # Won't build with pie options
    if [[ $CFLAGS =~ "-fno-pie" ]]; then
        LDFLAGS=${LDFLAGS//"-no-pie"}
        LDFLAGS=${LDFLAGS//"-nopie"}
        CFLAGS=${CFLAGS//"-fno-pie"}
    else
        LDFLAGS=${LDFLAGS//"-pie"}
        CFLAGS=${CFLAGS//"-fpie"}
    fi

    cd $subject_dir
    git clean -dfx -e /external/tarballs
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        ./autogen.sh
    make GMAKE_OPTIONS='VERBOSE=1'
    make install
    cd -

    cp $binary_path $target

    # Replace $ORIGIN in RUNPATH with actual program path.
    # This helps to find dependencies (with ldd) during rewriting.
    patchelf --set-rpath $program_dir $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q LibreOffice
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $subject_dir
    make subsequentcheck
    cd -
}

function smoke-args(){
    local target=$1
    cp $target $binary_path
    echo "$program_dir/soffice.bin --version"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
