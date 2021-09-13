FROM ubuntu:20.04

#Install essentials
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get update && apt-get -y install \ 
        git build-essential zip ccache junit4 libkrb5-dev nasm \
        graphviz python3 python3-dev qtbase5-dev libkf5coreaddons-dev \
        libkf5i18n-dev libkf5config-dev libkf5windowsystem-dev \
        libkf5kio-dev autoconf libcups2-dev libfontconfig1-dev \
        gperf default-jdk doxygen libxslt1-dev xsltproc libxml2-utils \
        libxrandr-dev bison flex libgtk-3-dev \
        libgstreamer-plugins-base1.0-dev libgstreamer1.0-dev \
        ant ant-optional sudo

#Create user
RUN adduser --disabled-password --gecos '' lo
RUN adduser lo sudo
RUN echo '%sudo ALL=(ALL) NOPASSWD:ALL' >> /etc/sudoers
USER lo
WORKDIR /home/lo

#Build LibreOffice
RUN git clone https://github.com/LibreOffice/core.git libreoffice
WORKDIR ./libreoffice
RUN ./autogen.sh
RUN make
RUN make install

#Run LibreOffice test
RUN make check

