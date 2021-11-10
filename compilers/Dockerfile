FROM ubuntu:20.04 as bloaty
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential cmake git

RUN git clone https://github.com/google/bloaty.git /bloaty
WORKDIR /bloaty
RUN git submodule update --init --recursive
RUN cmake .
# Do not use "-j" unless you have to - it might cause the build to fail (OOM?)
RUN make install 


FROM ubuntu:20.04

SHELL ["/bin/bash", "-c"]

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential clang-12 cmake curl wget \
        git git-lfs libtool libboost-dev software-properties-common \
        tclsh time libpcre++-dev libz-dev libfcgi-dev libssl-dev \
        bsdmainutils bc colordiff afl++

# clang-12 -> clang
RUN update-alternatives --install /usr/bin/clang   clang   /usr/bin/clang-12 100 && \
    update-alternatives --install /usr/bin/clang++ clang++ /usr/bin/clang++-12 100

# Bring in bloaty
COPY --from=bloaty /usr/local/bin/bloaty /usr/local/bin/bloaty

COPY afl-as/afl-ins-as.sh /usr/bin/afl-ins-as

########################################################################
## Tools

# Bring in ddisasm
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libboost_filesystem.so.1.71.0 /lib/x86_64-linux-gnu/libboost_filesystem.so.1.71.0
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libboost_program_options.so.1.71.0 /lib/x86_64-linux-gnu/libboost_program_options.so.1.71.0
COPY --from=grammatech/ddisasm /lib/libcapstone.so.5 /lib/libcapstone.so.5
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libgomp.so.1 /lib/x86_64-linux-gnu/libgomp.so.1
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb.so.1.* /usr/local/lib/
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb_layout.so.1 /usr/local/lib/libgtirb_layout.so.1
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb_pprinter.so.1 /usr/local/lib/libgtirb_pprinter.so.1
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libprotobuf.so.17 /lib/x86_64-linux-gnu/libprotobuf.so.17
COPY --from=grammatech/ddisasm /usr/local/bin/ddisasm /usr/local/bin/
COPY --from=grammatech/ddisasm /usr/local/bin/gtirb* /usr/local/bin/

ENV LD_LIBRARY_PATH=/usr/local/lib

# Bring in retrowrite
RUN apt-get -y install python-is-python3 python3-pip python3-venv
COPY --from=registry.gitlab.com/metis/lifter-eval/retrowrite /retrowrite /retrowrite
COPY --from=registry.gitlab.com/metis/lifter-eval/retrowrite /usr/local/lib/python3.8/dist-packages /usr/local/lib/python3.8/dist-packages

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

#Packages for Gnome calculator
RUN DEBIAN_FRONTEND=noninteractive apt-get -y install keyboard-configuration
RUN apt-get -y install libgtk-3-dev libgtksourceview-4-0 itstool libgee-0.8-dev libsoup-gnome2.4-dev meson valac libmpc-dev libgtksourceview-4-dev
RUN add-apt-repository ppa:apandada1/libhandy-1
RUN apt-get -y update
RUN apt-get -y install libhandy-1-0 libhandy-1-dev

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
            python3-dnspython \
            python3-gpg \
            python3-iso8601 \
            python3-markdown \
            python3-matplotlib \
            python3-pexpect \
            python3-pyasn1 \
            python3-setproctitle \
            xsltproc

#Packages for "bind"
RUN apt update -y\
    && apt install -y libuv1-dev libnghttp2-dev

#Packages for pidgin
RUN apt install -y intltool libgtk2.0-dev libsasl2-dev

#Packages for "asterisk"
RUN apt install -y libblocksruntime-dev libedit-dev

#Packages for "mosh"
RUN apt install -y libprotobuf-dev protobuf-compiler

#Packages for "filezilla"
RUN apt -y update && apt install -y libwxgtk3.0-gtk3-dev xdg-utils xvfb wget
RUN wget -O - https://www.gnupg.org/ftp/gcrypt/gnutls/v3.6/gnutls-3.6.16.tar.xz | tar -xJ
RUN cd gnutls-3.6.16 && ./configure --with-included-unistring && make && make install && cd .. && rm -r gnutls-3.6.16

#Packages for "sipwitch"
RUN apt -y update && apt install -y libucommon-dev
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

# Make possible to evaluate already built gcc/clang binaries using existing build directories produced for icx compiler or for Ubuntu 16 binaries.
# These build directories might have additional dynamic libraries with dependencies on intel linraries.
# Also, make possible to find all the dependency libraries (see `libs` function in "Makefile").
COPY --from=registry.gitlab.com/metis/lifter-eval/icx /opt/intel/oneapi/compiler/latest/linux/compiler/lib/intel64_lin /opt/intel/oneapi/compiler/latest/linux/compiler/lib/intel64_lin
COPY --from=registry.gitlab.com/metis/lifter-eval/icx /opt/intel/oneapi/intelpython/latest/lib /opt/intel/oneapi/intelpython/latest/lib
COPY --from=registry.gitlab.com/metis/lifter-eval:16 /lib/x86_64-linux-gnu /lib/x86_64-linux-gnu.lifter_eval-16
COPY --from=registry.gitlab.com/metis/lifter-eval:16 /usr/lib/x86_64-linux-gnu /usr/lib/x86_64-linux-gnu.lifter_eval-16
RUN    echo "/opt/intel/oneapi/compiler/latest/linux/compiler/lib/intel64_lin" >  /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/opt/intel/oneapi/intelpython/latest/lib"                         >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/lib/x86_64-linux-gnu.lifter_eval-16"                             >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/usr/lib/x86_64-linux-gnu.lifter_eval-16"                         >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && rm /etc/ld.so.cache && ldconfig

#  Make possible to evaluate AFL instrumentation in Zipr
RUN wget http://opensrc.pages.zephyr-software.com/libzafl/libzafl_latest_amd64.deb
RUN dpkg -i libzafl_latest_amd64.deb

# docker client
# COPY --from=docker:dind /usr/local/bin/docker /usr/local/bin/

# Normal run:
# docker run --rm -it -v $(pwd):/lifter-eval lifter-eval
#
# Run with "docker in docker":
# docker run --rm -it -v $(pwd):/lifter-eval --mount type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock registry.gitlab.com/metis/lifter-eval /bin/bash
#
# Run with a non-standard local results folder (useful to keep results organized locally):
# docker run --rm -it -v $(pwd):/lifter-eval -v $(pwd)/results-$SUBJECT:/lifter-eval/results registry.gitlab.com/metis/lifter-eval

# Pre-Populate shell history with useful command lines
RUN echo 'make -C lifter-eval -k results/$SUBJECT.{gcc,clang,icx}.{O0,O1,O2,O3,Os,Ofast}.{pie,nopie}.{strip,nostrip}.elf' > /root/.bash_history
