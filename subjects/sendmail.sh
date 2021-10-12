#!/bin/bash
#
# Control script for sendmail.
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
subject_dir=$this_dir/sendmail
binary_name=obj.Linux.$(uname -r).$(uname -i)/sendmail/sendmail
binary_path=$subject_dir/$binary_name

function compile(){
    target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir    
    git clean -dfx
    git apply --directory=subjects/sendmail $this_dir/sendmail.patch
    CC_="$CC" CFLAGS_="$CFLAGS" LDFLAGS_="$LDFLAGS" ./Build
    cd -

    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    target=$1
    $target -d|grep -q Version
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
