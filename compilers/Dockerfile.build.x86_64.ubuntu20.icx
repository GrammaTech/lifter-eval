# To build:
# docker build --progress plain -f compilers/icx/Dockerfile -t registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.icx compilers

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

# Pull in package lists
COPY /build-packages/ /build-packages/

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/common-packages.txt)

# Bring in icx
COPY --from=icx /opt/intel/ /opt/intel/
RUN echo ". /opt/intel/oneapi/setvars.sh" >> /root/.bashrc

########################################################################
## Subject Programs

# support `openssh` functional tests
RUN useradd sshd && mkdir /var/empty

#Dependencies for postfix
RUN cp /etc/apt/sources.list /etc/apt/sources.list~
RUN sed -Ei 's/^# deb-src /deb-src /' /etc/apt/sources.list
RUN apt-get update
RUN apt-get -y build-dep postfix

#Dependencies for "samba"
RUN apt install -y libgpgme-dev swig
RUN bash -c ". /opt/intel/oneapi/setvars.sh && pip install dnspython gpg iso8601 markdown matplotlib setproctitle"

#Dependencies for Gnome calculator
RUN add-apt-repository ppa:apandada1/libhandy-1

#Dependencies for "filezilla"
RUN apt -y update && DEBIAN_FRONTEND=noninteractive apt install -y $(cat /build-packages/filezilla.txt)
RUN wget -O - https://www.gnupg.org/ftp/gcrypt/gnutls/v3.6/gnutls-3.6.16.tar.xz | tar -xJ
RUN cd gnutls-3.6.16 && ./configure --with-included-unistring && make && make install && cd .. && rm -r gnutls-3.6.16

#Dependencies for "unrealircd"
RUN useradd unrealircd && mkdir /home/unrealircd && chown unrealircd:unrealircd /home/unrealircd

# Install all packages
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/*)

# Install latest AFL
RUN apt update -y && apt install -y gcc-9-plugin-dev
RUN git clone https://github.com/AFLplusplus/AFLplusplus.git
RUN cd AFLplusplus && make && make install

#  Make possible to evaluate AFL instrumentation in Zipr
RUN wget http://opensrc.pages.zephyr-software.com/libzafl/libzafl_latest_amd64.deb
RUN dpkg -i libzafl_latest_amd64.deb

RUN echo "/opt/intel/oneapi/intelpython/latest/lib" >> /etc/ld.so.conf.d/zzz_lifter_eval_intel.conf \
    && rm /etc/ld.so.cache && ldconfig

# Run "dyninst" rewritten binaries
COPY --from=registry.gitlab.com/grammatech/lifter-eval/dyninst /opt/dyninst-env/install /opt/dyninst-env/install
RUN cp -a /opt/dyninst-env/install/dyninst/lib/libdyninstAPI_RT.so* /lib/x86_64-linux-gnu/
COPY --from=registry.gitlab.com/grammatech/lifter-eval/dyninst /opt/dyninst-env/afl-dyninst/libAflDyninst.so /lib/x86_64-linux-gnu/
