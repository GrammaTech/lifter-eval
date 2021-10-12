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

EOF
    exit 0;
}

this_dir=$(realpath $(dirname $0))
subject_dir=$this_dir/samba
prefix=$subject_dir/inst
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
    target=$1
    LD_LIBRARY_PATH=$prefix/lib/private:$prefix/lib:$LD_LIBRARY_PATH\
        $target --help | grep smb.conf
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
