#!/bin/bash
#
# Control script for sqlite.
#

function help(){
    cat <<EOF
Driver script supporting the following commands:

compile .... build the subject
binaries ... print the names of the subject binaries
evaluate ... evaluate functionality exiting 0 on success

EOF
    exit 0;
}

function compile(){
    local target=$1
    echo TODO: Build respecting the value of CFLAGS.
    touch $target
}

function binaries(){
    echo TODO: Print the relative paths to the built binaries to STDOUT.
}

function evaluate(){
    echo TODO: Run the test suite in the directory exiting 0 on success and non-zero on failure.
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
