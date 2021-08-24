#!/bin/bash
#
# Control script for gnome-calculator.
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
    local dirname=$(dirname $0)/gnome-calculator/
    local OPT0='-O0'
    local OPT1='-O1'
    local OPT2='-O2'
    local OPT3='-O3'
    local OPTS='-Os'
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

    rm -rf $dirname/build
    mkdir $dirname/build 
    cd $dirname/build
    meson --prefix=/usr $meson_opt ..
    ninja
    cd -
    cp $dirname/build/src/gnome-calculator $target
}

function binaries(){
    echo build/src/gnome-calculator
}

function evaluate(){
    local dirname=$(dirname $0)/gnome-calculator/
    $dirname/build/src/gnome-calculator --version || return 1
    cd $dirname/build
    ninja test
}

case $1 in
    compile) compile $2;;
    binaries) binaries;;
    evaluate) evaluate;;
    *) help;;
esac
