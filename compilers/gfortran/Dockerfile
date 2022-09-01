# To build:
# docker build --progress plain -f compilers/gfortran/Dockerfile -t registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.gfortran compilers

FROM ubuntu:20.04

SHELL ["/bin/bash", "-c"]

# Pull in package lists
COPY /build-packages/ /build-packages/

# Install apt packages
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/common-packages.txt)

# Bring in gfortran
RUN apt-get -y gfortran

########################################################################
## Subject Programs


# Install all packages
RUN apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get -y install $(cat /build-packages/*)

# Install latest AFL
RUN apt update -y && apt install -y gcc-9-plugin-dev
RUN git clone https://github.com/AFLplusplus/AFLplusplus.git
RUN cd AFLplusplus && make && make install

#  Make possible to evaluate AFL instrumentation in Zipr
RUN wget http://opensrc.pages.zephyr-software.com/libzafl/libzafl_latest_amd64.deb
RUN dpkg -i libzafl_latest_amd64.deb

# Run "dyninst" rewritten binaries
COPY --from=registry.gitlab.com/grammatech/lifter-eval/dyninst /opt/dyninst-env/install /opt/dyninst-env/install
RUN cp -a /opt/dyninst-env/install/dyninst/lib/libdyninstAPI_RT.so* /lib/x86_64-linux-gnu/
COPY --from=registry.gitlab.com/grammatech/lifter-eval/dyninst /opt/dyninst-env/afl-dyninst/libAflDyninst.so /lib/x86_64-linux-gnu/
