FROM ubuntu:20.04

RUN apt-get update && \
    apt-get upgrade -y && \
    DEBIAN_FRONTEND=noninteractive \
    apt-get install -y autoconf automake bison build-essential ca-certificates \
        clang cmake curl g++ gcc git gzip libacl1-dev libattr1-dev \
        libboost-all-dev libbz2-dev libelf-dev libelf1 libiberty-dev \
        liblz4-dev liblzma-dev liblzo2-dev libpcap-dev libssl-dev libtool \
        libtool-bin libxml2-dev libz-dev make make ninja-build \
        python-is-python3 python3-pip python3-venv shtool tar unzip vim wget \
        xz-utils zip zlib1g

RUN pip3 install --upgrade wheel pip

RUN git clone https://github.com/HexHive/retrowrite
WORKDIR /retrowrite
RUN pip3 install -r requirements.txt
RUN git submodule update --init --checkout third-party/capstone
RUN cd third-party/capstone && make
RUN cd third-party/capstone/bindings/python && make && make install
