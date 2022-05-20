# To build:
# docker build --progress plain -f compilers/obfuscator-llvm/Dockerfile -t registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.ollvm compilers

FROM ubuntu:20.04

RUN apt update -y \
 && DEBIAN_FRONTEND=noninteractive \
    apt install -y build-essential cmake git git-lfs python3 \
        patchelf

RUN cd / \
 && git clone -b llvm-4.0 https://github.com/obfuscator-llvm/obfuscator.git \
 && sed -i \
        -e 's/ThenGen = \[&D, &CGF, Device]/ThenGen = [\&D, Device]/' \
        -e 's/BeginThenGen = \[&D, &CGF, Device/BeginThenGen = [\&D, Device/' \
        -e 's/EndThenGen = \[&CGF, Device/EndThenGen = [Device/' \
        /obfuscator/tools/clang/lib/CodeGen/CGOpenMPRuntime.cpp \
 && sed -i \
        -e 's/std::vector<char>> readMem/std::vector<uint8_t>> readMem/' \
        /obfuscator/include/llvm/ExecutionEngine/Orc/OrcRemoteTargetClient.h

# -DLLVM_INCLUDE_TESTS=OFF sidesteps this error:
#    add_custom_target cannot create target "check-llvm-bindings-ocaml"
#    because another target with the same name already exists
#
# make -j7 takes ~30 minutes
# Alt: cmake --build . --target install
RUN mkdir /build \
 && cd /build \
 && cmake -DCMAKE_BUILD_TYPE=Release -DLLVM_INCLUDE_TESTS=OFF /obfuscator \
 && make -j4 install

# Pull in package lists
COPY /build-packages/ /build-packages/

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/common-packages.txt | grep -v clang)

########################################################################
## Subject Programs

#Dependencies for postfix
RUN cp /etc/apt/sources.list /etc/apt/sources.list~
RUN sed -Ei 's/^# deb-src /deb-src /' /etc/apt/sources.list
RUN apt-get update
RUN apt-get -y build-dep postfix

#Packages for "sipwitch"
RUN apt -y update && apt install -y libucommon-dev wget
# "libosip2" and "libeXosip2" are also required: use older version 4.1 since the current 5.2 is incompatible with current "sipwitch"
# also disable "openssl" for "libeXosip2" since its newer system's version is incompatible with older "libeXosip2"
RUN wget -O - http://ftp.gnu.org/gnu/osip/libosip2-4.1.0.tar.gz | tar -xz
RUN cd libosip2-4.1.0 && ./autogen.sh && ./configure && make && make install && cd .. && rm -r libosip2-4.1.0
RUN wget -O - http://download.savannah.nongnu.org/releases/exosip/libeXosip2-4.1.0.tar.gz | tar -xz
RUN cd libeXosip2-4.1.0 && ./autogen.sh && ./configure --enable-openssl=no && make && make install && cd .. && rm -r libeXosip2-4.1.0

#Dependencies for Gnome calculator
RUN add-apt-repository ppa:apandada1/libhandy-1

# Install all packages
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/* | grep -v clang)

# Run "dyninst" rewritten binaries
COPY --from=registry.gitlab.com/grammatech/lifter-eval/dyninst /opt/dyninst-env/install/dyninst/lib/libdyninstAPI_RT.so* /lib/x86_64-linux-gnu/
