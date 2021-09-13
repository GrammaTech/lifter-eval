FROM ubuntu:20.04

RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get update && apt-get -y install \ 
        git build-essential zip ccache junit4 libkrb5-dev nasm \
        graphviz python3 python3-dev qtbase5-dev libkf5coreaddons-dev \
        libkf5i18n-dev libkf5config-dev libkf5windowsystem-dev \
        libkf5kio-dev autoconf libcups2-dev libfontconfig1-dev \
        gperf default-jdk doxygen libxslt1-dev xsltproc libxml2-utils \
        libxrandr-dev bison flex libgtk-3-dev \
        libgstreamer-plugins-base1.0-dev libgstreamer1.0-dev \
        ant ant-optional wget libssl libncursesw5-dev

# Install bloat version 1.73 
RUN wget https://boostorg.jfrog.io/artifactory/main/release/1.73.0/source/boost_1_73_0.tar.gz 
RUN tar -xf boost_1_73_0.tar.gz

# Install mysql
RUN git clone https://github.com/mysql/mysql-server.git
WORKDIR mysql-server
RUN git checkout mysql-cluster-8.0.24
RUN mkdir ./bld
WORKDIR ./bld
RUN cmake ..
RUN make
RUN make install

# Testing mysql 
RUN make test

