FROM ubuntu:20.04

SHELL ["/bin/bash", "-c"]

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential cmake curl \
    git libtool libboost-dev software-properties-common \
    make g++ libreadline-dev gdb lsb-release unzip \
    libc6-dbg libstdc++6-10-dbg \
    time

# Clone and build
RUN git clone --branch=ubuntu20.04 https://github.com/columbia/egalito.git /egalito
WORKDIR /egalito
# Switch to https submodules to clone w/o authentication.
RUN sed -i 's|git@github.com:|https://github.com/|' .gitmodules
RUN git submodule update --init --recursive
# Force the path to the debug libC which lives in a separate location on Ubuntu 20.04.
RUN sed -i 's|^LIBC = .*$|LIBC = /usr/lib/debug/lib/x86_64-linux-gnu/libc-2.31.so|' dep/rtld/Makefile
RUN make

# AFL instrumentation requires all the shared library dependencies to be available
COPY --from=registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20 /lib/x86_64-linux-gnu /lib/x86_64-linux-gnu.lifter_eval
COPY --from=registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20 /usr/lib/x86_64-linux-gnu /usr/lib/x86_64-linux-gnu.lifter_eval
COPY --from=registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu16 /lib/x86_64-linux-gnu /lib/x86_64-linux-gnu.lifter_eval-16
COPY --from=registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu16 /usr/lib/x86_64-linux-gnu /usr/lib/x86_64-linux-gnu.lifter_eval-16
COPY --from=registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.icx /opt/intel/oneapi/compiler/latest/linux/compiler/lib/intel64_lin /opt/intel/oneapi/compiler/latest/linux/compiler/lib/intel64_lin
COPY --from=registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.icx /opt/intel/oneapi/intelpython/latest/lib /opt/intel/oneapi/intelpython/latest/lib
RUN    echo "/lib/x86_64-linux-gnu.lifter_eval"                                >  /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/usr/lib/x86_64-linux-gnu.lifter_eval"                            >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/lib/x86_64-linux-gnu.lifter_eval-16"                             >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/usr/lib/x86_64-linux-gnu.lifter_eval-16"                         >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/opt/intel/oneapi/compiler/latest/linux/compiler/lib/intel64_lin" >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && echo "/opt/intel/oneapi/intelpython/latest/lib"                         >> /etc/ld.so.conf.d/zzz_lifter_eval.conf \
    && rm /etc/ld.so.cache && ldconfig
