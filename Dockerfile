FROM ubuntu:20.04 as bloaty
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential cmake git

RUN git clone https://github.com/google/bloaty.git /bloaty
WORKDIR /bloaty
RUN git submodule update --init --recursive
RUN cmake .
RUN make install -j

FROM ubuntu:20.04 as icc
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
        git libtool libboost-dev software-properties-common \
        tclsh time libpcre++-dev libz-dev libfcgi-dev libssl-dev \
        bsdmainutils bc colordiff

# Bring in bloaty
COPY --from=bloaty /usr/local/bin/bloaty /usr/local/bin/bloaty

# Bring in icc
COPY --from=icc /opt/intel/ /opt/intel/
RUN echo ". /opt/intel/oneapi/setvars.sh" >> /root/.bashrc

# Bring in ddisasm
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libboost_filesystem.so.1.71.0 /lib/x86_64-linux-gnu/libboost_filesystem.so.1.71.0
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libboost_program_options.so.1.71.0 /lib/x86_64-linux-gnu/libboost_program_options.so.1.71.0
COPY --from=grammatech/ddisasm /lib/libcapstone.so.5 /lib/libcapstone.so.5
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libgomp.so.1 /lib/x86_64-linux-gnu/libgomp.so.1
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb.so.1.10.4 /usr/local/lib/libgtirb.so.1.10.4
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb_layout.so.1 /usr/local/lib/libgtirb_layout.so.1
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb_pprinter.so.1 /usr/local/lib/libgtirb_pprinter.so.1
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libprotobuf.so.17 /lib/x86_64-linux-gnu/libprotobuf.so.17
COPY --from=grammatech/ddisasm /usr/local/bin/ddisasm /usr/local/bin/
COPY --from=grammatech/ddisasm /usr/local/bin/gtirb* /usr/local/bin/

ENV LD_LIBRARY_PATH=/usr/local/lib

# Bring in retrowrite
RUN apt-get -y install python-is-python3 python3-pip python3-venv
COPY --from=retrowrite /retrowrite /retrowrite
COPY --from=retrowrite /usr/local/lib/python3.8/dist-packages /usr/local/lib/python3.8/dist-packages

# Bring in Uroboros
RUN apt-get -y install python2
COPY --from=uroboros /uroboros/ /uroboros/
COPY --from=uroboros /usr/lib/ocaml/ /usr/lib/ocaml/

# Bring in multiverse
COPY --from=multiverse /multiverse /multiverse
COPY --from=multiverse /usr/local/lib/python2.7/ /usr/local/lib/python2.7/

# Bring in mctoll
COPY --from=mctoll /llvm-project /llvm-project

# Try to bring in mcsema
COPY --from=mcsema /mcsema /mcsema
COPY --from=mcsema /usr/local/bin /usr/local/bin
COPY --from=mcsema /usr/lib/python3/dist-packages/pkg_resources/ /usr/lib/python3/dist-packages/pkg_resources/
COPY --from=mcsema /opt/ida-7.0 /opt/ida-7.0
COPY --from=mcsema /opt/trailofbits /opt/trailofbits
COPY --from=mcsema /usr/lib/python2.7/ /usr/lib/python2.7/
COPY --from=mcsema /usr/lib/python3/ /usr/lib/python3/
COPY --from=mcsema /usr/lib/python3.6/ /usr/lib/python3.6/
COPY --from=mcsema /usr/lib/python3.8/ /usr/lib/python3.8/
COPY --from=mcsema /usr/local/lib/python2.7 /usr/local/lib/python2.7
COPY --from=mcsema /usr/local/lib/python3.6 /usr/local/lib/python3.6
COPY --from=mcsema /usr/local/lib/python3.8 /usr/local/lib/python3.8
COPY --from=mcsema /root/.idapro/ /root/.idapro/
COPY --from=mcsema /usr/lib/x86_64-linux-gnu/libpython2.7.so.1.0  /usr/lib/x86_64-linux-gnu/libpython2.7.so.1.0 
COPY tools/mcsema/mcsema-lift /usr/local/bin/mcsema-lift
COPY tools/mcsema/mcsema-reassemble /usr/local/bin/mcsema-reassemble

# Packages for lighttpd
RUN apt-get -y install autoconf automake libtool m4 libpcre3-dev pkg-config

<<<<<<< HEAD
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

# Normal run:
# docker run --rm -it -v $(pwd):/lifter-eval lifter-eval
#
# Run with "docker in docker":
# docker run --rm -it -v $(pwd):/lifter-eval --mount type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock lifter-eval /bin/bash
#
# make -C lifter-eval -k results/{hello,sqlite,nginx,lighttpd}.{gcc,clang,icx}.{O0,O1,O2,O3,Os,Ofast}.{pie,nopie}.{strip,nostrip}.{ddisasm,retrowrite}.rewritten.size
CMD make -C lifter-eval -j -k
