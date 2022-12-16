#!/bin/bash
#
# Control script for mysql.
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
subject_dir=$this_dir/mysql
prefix=$subject_dir/inst-path-long-enough-for-patchelf
build_dir=$subject_dir/build
binary_name=mysqld
binary_path=$prefix/usr/local/mysql/bin/$binary_name

function compile(){
    local target=$1

    declare -A cpp_compiler=(["gcc"]="g++" ["clang"]="clang++" ["icx"]="icpx")
    CC=${CC:?Please specify the compiler with CC}
    CFLAGS=${CFLAGS:?Please specify the compiler with CFLAGS}

    save_cwd=$(pwd)
    cd $subject_dir
    local boost_name=boost_1_73_0
    git clean -dfx -e $boost_name
    if [ ! -d $boost_name ]; then
        wget -O - https://boostorg.jfrog.io/artifactory/main/release/1.73.0/source/$boost_name.tar.gz \
            | tar -xz
    fi
    mkdir -p $build_dir
    cd $build_dir
    CFLAGS="$CFLAGS -DNDEBUG" # trying to workaround "error: use of undeclared identifier 'debug_sync_set_action'"
    CXX="${cpp_compiler[$CC]}" CXXFLAGS="$CFLAGS" \
        cmake -DWITH_BOOST=$subject_dir/$boost_name -DCMAKE_BUILD_TYPE:STRING=None -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON -DCMAKE_INSTALL_RPATH=$prefix/usr/local/mysql/lib/private ..
    make -j 2
    make DESTDIR=$prefix install

    cd $save_cwd
    cp $binary_path $target
}

function binaries(){
    echo $binary_path
}

function smoke-test(){
    script --command "$(smoke-args $1)" /dev/stderr | grep -q MySQL
}

function evaluate(){
    local target=$1
    cp $target $binary_path
    cd $prefix/usr/local/mysql/mysql-test
    # do not run the whole test suite, it runs forever and some test fail
    # "engines/funcs" suite runs for ~40 minutes and seems good enough
    ./mysql-test-run.pl --big-test --suite=engines/funcs
    cd -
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
