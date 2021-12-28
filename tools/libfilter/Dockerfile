FROM registry.gitlab.com/grammatech/egalito/libfilter/ubuntu20

SHELL ["/bin/bash", "-c"]

RUN apt-get -y update && \
    apt-get -y install autoconf build-essential cmake curl \
    git libtool libboost-dev software-properties-common \
    make g++ libreadline-dev gdb lsb-release unzip \
    libc6-dbg libstdc++6-10-dbg \
    time

# Clone and build
RUN git clone --branch=master https://gitlab.com/GrammaTech/egalito/libfilter.git /libfilter
WORKDIR /libfilter
RUN git submodule update --init
RUN cd extraction/sysfilter && git submodule update --init && cd /libfilter
# Ignore private submodules when cloning egalito
RUN cd extraction/sysfilter/extraction/egalito && \
    git -c submodule.docs.update=none \
    -c submodule.test/binary.update=none \
    submodule update --init --recursive && \
    echo -e "all:\nsymlinks:\n" > test/binary/Makefile && \
    cd /libfilter
RUN make -j$(nproc)
