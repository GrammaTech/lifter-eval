#!/bin/bash
#
# Control script for samba.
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
subject_dir=$this_dir/samba
prefix=$subject_dir/inst-path-long-enough-for-patchelf
binary_path=$prefix/sbin/samba

function compile(){
    target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}
    
    export PATH=$subject_dir/buildtools/bin:$PATH
    cd $subject_dir
    
    # Passing CFLAGS/LDFLAGS directly causes "configure" errors:
    # remove pie-related flags and use configure's options instead.
    if [[ $CFLAGS =~ "-fno-pie" ]]; then
        pie_arg=--without-pie
        LDFLAGS=${LDFLAGS//"-no-pie"}
        LDFLAGS=${LDFLAGS//"-nopie"}
        CFLAGS=${CFLAGS//"-fno-pie"}
    else
        pie_arg=--with-pie
        LDFLAGS=${LDFLAGS//"-pie"}
        CFLAGS=${CFLAGS//"-fpie"}
    fi
    
    # Patch to support pie options and building with icx
    git checkout -- .
    git apply $this_dir/samba.patch

    git clean -dfx
    waf configure --prefix=$prefix $pie_arg
    waf # -v
    waf install
    cd -

    cp -a $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q smb.conf
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args(){
    local target=$1
    echo "$target --help"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
