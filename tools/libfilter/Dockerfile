FROM registry.gitlab.com/grammatech/egalito/libfilter/ubuntu20_eval

########################################################################
## Subject dependencies are required for Libfilter to work
## This setup should reflect /compilers/Dockerfile.build

# Pull in package lists
COPY /build-packages/ /build-packages/

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/common-packages.txt)

# clang-12 -> clang
RUN update-alternatives --install /usr/bin/clang   clang   /usr/bin/clang-12 100 && \
    update-alternatives --install /usr/bin/clang++ clang++ /usr/bin/clang++-12 100

########################################################################
## Subject Programs

#Dependencies for postfix
RUN cp /etc/apt/sources.list /etc/apt/sources.list~
RUN sed -Ei 's/^# deb-src /deb-src /' /etc/apt/sources.list
RUN apt-get update
RUN apt-get -y build-dep postfix

#Dependencies for Gnome calculator
RUN add-apt-repository ppa:apandada1/libhandy-1

#Dependencies for "filezilla"
RUN apt -y update && DEBIAN_FRONTEND=noninteractive apt install -y $(cat /build-packages/filezilla.txt)
RUN wget -O - https://www.gnupg.org/ftp/gcrypt/gnutls/v3.6/gnutls-3.6.16.tar.xz | tar -xJ
RUN cd gnutls-3.6.16 && ./configure --with-included-unistring && make && make install && cd .. && rm -r gnutls-3.6.16

# Install all packages
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/*)
