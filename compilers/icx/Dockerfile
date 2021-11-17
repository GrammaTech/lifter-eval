FROM ubuntu:20.04 as icx
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install wget software-properties-common coreutils

RUN wget https://apt.repos.intel.com/intel-gpg-keys/GPG-PUB-KEY-INTEL-SW-PRODUCTS.PUB -O - |apt-key add -
RUN echo "deb https://apt.repos.intel.com/oneapi all main" |tee /etc/apt/sources.list.d/oneAPI.list
RUN add-apt-repository "deb https://apt.repos.intel.com/oneapi all main"
RUN apt -y install intel-basekit

FROM ubuntu:20.04

SHELL ["/bin/bash", "-c"]

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential clang cmake curl wget \
        git git-lfs libtool libboost-dev software-properties-common \
        tclsh time libpcre++-dev libz-dev libfcgi-dev libssl-dev \
        bsdmainutils bc colordiff \
        patchelf

# Install latest AFL
RUN apt update -y && apt install -y gcc-9-plugin-dev
RUN git clone https://github.com/AFLplusplus/AFLplusplus.git
RUN cd AFLplusplus && make && make install

# Bring in icx
COPY --from=icx /opt/intel/ /opt/intel/
RUN echo ". /opt/intel/oneapi/setvars.sh" >> /root/.bashrc

# Packages required to build subject applications
RUN apt-get install -y autoconf automake libboost-chrono-dev libboost-filesystem-dev \
    libboost-iostreams-dev libboost-program-options-dev libboost-system-dev libboost-test-dev \
    libboost-thread-dev libcppunit-dev libevent-dev libfcgi-dev libpcre++-dev libpcre3-dev \
    libssl-dev libtool libtool-bin libz-dev m4 pkg-config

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
            swig \
            xsltproc
RUN bash -c ". /opt/intel/oneapi/setvars.sh && pip install dnspython gpg iso8601 markdown matplotlib setproctitle"

#Packages for "bind"
RUN apt update -y\
    && apt install -y libuv1-dev libnghttp2-dev

#Packages for pidgin
RUN apt install -y intltool libgtk2.0-dev libsasl2-dev libxml2-dev

#Packages for "asterisk"
RUN apt install -y libblocksruntime-dev libedit-dev

#Packages for "mosh"
RUN apt install -y libprotobuf-dev protobuf-compiler

#Packages for "filezilla"
RUN apt-get -y update && DEBIAN_FRONTEND=noninteractive apt install -y libwxgtk3.0-gtk3-dev xdg-utils xvfb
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

RUN echo "/opt/intel/oneapi/intelpython/latest/lib" >> /etc/ld.so.conf.d/zzz_lifter_eval_intel.conf \
    && rm /etc/ld.so.cache && ldconfig
