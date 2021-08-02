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
        git libtool libboost-dev software-properties-common \
        tclsh time libpcre++-dev libz-dev libfcgi-dev libssl-dev \
        bsdmainutils bc colordiff afl++

# Bring in icx
COPY --from=icx /opt/intel/ /opt/intel/
RUN echo ". /opt/intel/oneapi/setvars.sh" >> /root/.bashrc
