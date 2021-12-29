FROM registry.gitlab.com/grammatech/egalito/libfilter/ubuntu20_eval

SHELL ["/bin/bash", "-c"]

RUN apt-get -y update && \
    apt-get -y install autoconf build-essential cmake curl \
    git libtool libboost-dev software-properties-common \
    make g++ libreadline-dev gdb lsb-release unzip \
    libc6-dbg libstdc++6-10-dbg \
    time
