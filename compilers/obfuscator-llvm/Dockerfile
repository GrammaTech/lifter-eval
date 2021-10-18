# docker build -t registry.gitlab.com/metis/lifter-eval/ollvm .

FROM ubuntu:20.04

RUN apt update -y \
 && DEBIAN_FRONTEND=noninteractive \
    apt install -y build-essential cmake git git-lfs python3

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

########################################################################
## Subject Programs

# Packages for lighttpd
RUN apt-get -y install autoconf automake libtool m4 libpcre3-dev pkg-config

# Packages for bitcoin
RUN apt-get -y install \
        libboost-system-dev libboost-filesystem-dev libboost-chrono-dev \
        libboost-program-options-dev libboost-test-dev libboost-thread-dev \
        libboost-iostreams-dev libevent-dev

# Packages for vim
RUN apt-get -y install autoconf automake libtool libtool-bin

#Pacakges for memecached
RUN apt-get -y install libevent-dev

#Packages for squid
RUN apt-get -y install libcppunit-dev

#Packages for postfix
RUN cp /etc/apt/sources.list /etc/apt/sources.list~
RUN sed -Ei 's/^# deb-src /deb-src /' /etc/apt/sources.list
RUN apt-get update
RUN apt-get -y build-dep postfix

#Packages for "poppler"
RUN apt update -y\
    && DEBIAN_FRONTEND=noninteractive\
        apt install -y build-essential cmake git libboost-dev libcairo-dev liblcms2-dev libjpeg-dev libfontconfig-dev libfreetype6-dev libgtk-3-dev libopenjp2-7-dev libtiff-dev qt5-default

#Packages for "samba"
RUN apt update -y\
    && DEBIAN_FRONTEND=noninteractive\
        apt install -y\
            bison \
            flex \
            glusterfs-common \
            heimdal-multidev \
            libacl1-dev \
            libarchive-dev \
            libattr1-dev \
            libavahi-common-dev \
            libblkid-dev \
            libbsd-dev \
            libcap-dev \
            libcephfs-dev \
            libcups2-dev \
            libdbus-1-dev \
            libglib2.0-dev \
            libgnutls28-dev \
            libgpgme11-dev \
            libicu-dev \
            libjansson-dev \
            libjs-jquery \
            libjson-perl \
            libkrb5-dev \
            libldap2-dev \
            liblmdb-dev \
            libncurses5-dev \
            libpam0g-dev \
            libparse-yapp-perl \
            libpcap-dev \
            libpopt-dev \
            libreadline-dev \
            libsystemd-dev \
            libtasn1-bin \
            libtasn1-dev \
            libtracker-sparql-2.0-dev \
            libunwind-dev \
            lmdb-utils \
            perl \
            perl-modules \
            pkg-config \
            python3-cryptography \
            python3-dev \
            python3-dnspython \
            python3-gpg \
            python3-iso8601 \
            python3-markdown \
            python3-matplotlib \
            python3-pexpect \
            python3-pyasn1 \
            python3-setproctitle \
            xsltproc

#Packages for pidgin
RUN apt install -y intltool libgtk2.0-dev libsasl2-dev

#Packages for "asterisk"
RUN apt install -y libblocksruntime-dev libedit-dev

#Packages for "mosh"
RUN apt install -y libprotobuf-dev protobuf-compiler

#Packages for "filezilla"
RUN apt -y update && DEBIAN_FRONTEND=noninteractive\
    apt install -y libwxgtk3.0-gtk3-dev xdg-utils xvfb
RUN wget -O - https://www.gnupg.org/ftp/gcrypt/gnutls/v3.6/gnutls-3.6.16.tar.xz | tar -xJ
RUN cd gnutls-3.6.16 && ./configure --with-included-unistring && make && make install && cd .. && rm -r gnutls-3.6.16

#Packages for "sipwitch"
RUN apt -y update && apt install -y libucommon-dev wget
# "libosip2" and "libeXosip2" are also required: use older version 4.1 since the current 5.2 is incompatible with current "sipwitch"
# also disable "openssl" for "libeXosip2" since its newer system's version is incompatible with older "libeXosip2"
RUN wget -O - http://ftp.gnu.org/gnu/osip/libosip2-4.1.0.tar.gz | tar -xz
RUN cd libosip2-4.1.0 && ./autogen.sh && ./configure && make && make install && cd .. && rm -r libosip2-4.1.0
RUN wget -O - http://download.savannah.nongnu.org/releases/exosip/libeXosip2-4.1.0.tar.gz | tar -xz
RUN cd libeXosip2-4.1.0 && ./autogen.sh && ./configure --enable-openssl=no && make && make install && cd .. && rm -r libeXosip2-4.1.0

#Packages for "openvpn"
RUN apt -y update && apt install -y liblz4-dev liblzo2-dev

#Packages for "monero"
RUN apt -y update && apt install -y libboost-locale-dev libunbound-dev libzmq3-dev

#Packages for "snort"
RUN apt -y update && apt install -y libhwloc-dev libluajit-5.1-dev

#Packages for "sqlite"
RUN apt -y update && apt install -y tclsh

#Packages for "unrealirc"
RUN apt -y update && apt install -y libargon2-dev

#Packages for "LibreOffice"
RUN apt-get update -y && apt-get -y install \ 
        git zip ccache junit4 libkrb5-dev nasm \
        graphviz qtbase5-dev libkf5coreaddons-dev \
        libkf5i18n-dev libkf5config-dev libkf5windowsystem-dev \
        libkf5kio-dev autoconf libcups2-dev libfontconfig1-dev \
        gperf default-jdk doxygen libxslt1-dev xsltproc libxml2-utils \
        libxrandr-dev bison flex libgtk-3-dev \
        libgstreamer-plugins-base1.0-dev libgstreamer1.0-dev \
        ant ant-optional \
        patchelf
