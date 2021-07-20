FROM ubuntu:20.04

SHELL ["/bin/bash", "-c"]

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential gcc-multilib g++-multilib \
    git curl python-is-python2
RUN curl https://bootstrap.pypa.io/pip/2.7/get-pip.py --output get-pip.py
RUN python2 get-pip.py
RUN pip2 install pwntools pyelftools pathlib2

# Clone and build
RUN git clone https://github.com/utds3lab/multiverse.git
RUN git clone https://github.com/baumane/capstone.git /multiverse/capstone
RUN git clone https://github.com/schieb/ELFManip.git /multiverse/ELFManip

WORKDIR /multiverse/ELFManip
RUN python setup.py install

WORKDIR /multiverse/capstone
RUN make
WORKDIR /multiverse/capstone/bindings/python
RUN make install

WORKDIR /multiverse
RUN make
