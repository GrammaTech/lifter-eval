#!/bin/bash
#
# Control script for postfix.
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
subject_dir=$this_dir/postfix
binary_name=postfix
binary_path=$subject_dir/bin/$binary_name

function compile(){
    local target=$1

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    cd $subject_dir/
    git checkout -- .
    make tidy
    make makefiles CC=$CC OPT="$CFLAGS $LDFLAGS"
    make
    cd -
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
    # There are number of other programs generated. They are commented below.
    #echo bin/postalias
    #echo bin/postcat
    #echo bin/postconf
    #echo bin/postdrop
    #echo bin/postkick
    #echo bin/postlock
    #echo bin/postlog
    #echo bin/postmap
    #echo bin/postmulti
    #echo bin/postqueue
    #echo bin/postsuper
    #echo bin/posttls-finger
    #echo bin/qmqp-sink
    #echo bin/qmqp-source
    #echo bin/sendmail
    #echo bin/smtp-sink
    #echo bin/smtp-source
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q "usage: .* config_dir"
    #$dirname/bin/postalias --version
    #$dirname/bin/postcat --version
    #$dirname/bin/postconf -d
    #$dirname/bin/postdrop --version
    #$dirname/bin/postfix --version
    #$dirname/bin/postkick --version
    #$dirname/bin/postlock --version
    #$dirname/bin/postlog --version
    #$dirname/bin/postmap --version
    #$dirname/bin/postmulti --version
    #$dirname/bin/postqueue --version
    #$dirname/bin/postsuper --version
    #$dirname/bin/posttls-finger --version
    #$dirname/bin/qmqp-sink --version
    #$dirname/bin/qmqp-source --version
    #$dirname/bin/sendmail --version
    #$dirname/bin/postmap --version
    #$dirname/bin/smtp-sink --version
    #$dirname/bin/smtp-source --version
}

function evaluate(){
    echo "no functional tests exist for the program"
    return 1
}

function smoke-args(){
    # We need to think how to test postfix. Calling with the `--version` option just gives the `invalid option` error. Only postconf gives reasonable output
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
