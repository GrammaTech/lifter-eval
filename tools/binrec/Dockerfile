FROM ubuntu:20.04

RUN apt update -y\
    && DEBIAN_FRONTEND=noninteractive\
       apt install -y curl bison build-essential flex git clang-12 cmake g++-multilib gcc-multilib libglib2.0-dev liblua5.1-dev libsigc++-2.0-dev lld llvm-12-dev lua5.3 nasm nlohmann-json3-dev python2 subversion zlib1g-dev

RUN ln -s /usr/bin/clang-12 /usr/bin/clang \
 && ln -s /usr/bin/clang++-12 /usr/bin/clang++ \
 && ln -s /usr/bin/llvm-link-12 /usr/bin/llvm-link \
 && ln -s /usr/bin/llvm-dis-12 /usr/bin/llvm-dis \
 && ln -s /usr/bin/llc-12 /usr/bin/llc

ARG S2EDIR=/binrec
ENV S2EDIR=${S2EDIR}