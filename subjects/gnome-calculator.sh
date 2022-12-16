#!/bin/bash
#
# Control script for gnome-calculator.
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
subject_dir=$this_dir/gnome-calculator
binary_name=gnome-calculator
binary_path=$subject_dir/build/src/$binary_name

function compile(){
    local target=$1
    local OPT0='-O0'
    local OPT1='-O1'
    local OPT2='-O2'
    local OPT3='-O3'
    local OPTS='-Os'
    local OPTFAST='-Ofast'
    local meson_opt=''

    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    case $CFLAGS in
        *"$OPT0"*)
        meson_opt='--optimization=0'
        ;;
        *"$OPT1"*)
        meson_opt='--optimization=1'
        ;;
        *"$OPT2"*)
        meson_opt='--optimization=2'
        ;;
        *"$OPT3"*)
        meson_opt='--optimization=3'
        ;;
        *"$OPTS"*)
        meson_opt='--optimization=s'
        ;;
        *"$OPTFAST"*)
        echo "$OPTFAST is not supported" >&2
        return 2
        ;;
        *)
        # if no optimization - set it to 0
        meson_opt='--optimization=0'
        ;;
    esac
    # no-pie not supported - skip
    if ! [[ $CFLAGS == *"-fpie"* ]]; then
        return 2
    fi
    # gcc is the only official gnome compiler
    # theoretically clang can be used via `update-alternatives --set cc /usr/bin/clang`
    if [ $CC != 'gcc' ]
    then
        return 2
    fi

    # CC CFLAG and LDFLAGS interfere with the meson-generated build config so clear them
    export CC=''
    export CFLAGS=''
    export LDFLAGS=''

    rm -rf $subject_dir/build
    mkdir $subject_dir/build 
    cd $subject_dir/build
    meson --prefix=/usr $meson_opt ..
    ninja -v
    cd -
    cp $binary_path $target
}

function binaries(){
    echo build/src/gnome-calculator
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q $(basename $binary_path)
}

function evaluate(){
    local target=$1
    cp -a $target $binary_path
    cd $subject_dir/build
    ninja test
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
