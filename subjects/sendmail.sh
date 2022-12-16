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
afl-args ... print arguments to use with afl-fuzz

EOF
    exit 1;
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
    script --command "$(smoke-args $1)" /dev/stderr | grep -q Version
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args(){
    local target=$1
    echo "$target -d"
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate $2;;
    smoke-test) smoke-test $2;;
    afl-args) smoke-args $2;;
    *) help;;
esac
