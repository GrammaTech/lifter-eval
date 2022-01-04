FROM ubuntu:20.04 as bloaty
RUN export DEBIAN_FRONTEND=noninteractive
RUN ln -fs /usr/share/zoneinfo/America/New_York /etc/localtime
RUN apt-get -y update && \
    apt-get -y install autoconf build-essential cmake git

RUN git clone https://github.com/google/bloaty.git /bloaty
WORKDIR /bloaty
RUN git submodule update --init --recursive
RUN cmake .
# Do not use "-j" unless you have to - it might cause the build to fail (OOM?)
RUN make install 


FROM registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20

# Install latest AFL
RUN apt update -y && apt install -y gcc-9-plugin-dev
RUN git clone https://github.com/AFLplusplus/AFLplusplus.git
RUN cd AFLplusplus && make && make install

# Bring in bloaty
COPY --from=bloaty /usr/local/bin/bloaty /usr/local/bin/bloaty

########################################################################
## Tools

# Bring in ddisasm
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libboost_filesystem.so.1.71.0 /lib/x86_64-linux-gnu/libboost_filesystem.so.1.71.0
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libboost_program_options.so.1.71.0 /lib/x86_64-linux-gnu/libboost_program_options.so.1.71.0
COPY --from=grammatech/ddisasm /lib/libcapstone.so.5 /lib/libcapstone.so.5
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libgomp.so.1 /lib/x86_64-linux-gnu/libgomp.so.1
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb.so.1.* /usr/local/lib/
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb_layout.so.1 /usr/local/lib/libgtirb_layout.so.1
COPY --from=grammatech/ddisasm /usr/local/lib/libgtirb_pprinter.so.1 /usr/local/lib/libgtirb_pprinter.so.1
COPY --from=grammatech/ddisasm /lib/x86_64-linux-gnu/libprotobuf.so.17 /lib/x86_64-linux-gnu/libprotobuf.so.17
COPY --from=grammatech/ddisasm /usr/local/bin/ddisasm /usr/local/bin/
COPY --from=grammatech/ddisasm /usr/local/bin/gtirb* /usr/local/bin/

ENV LD_LIBRARY_PATH=/usr/local/lib

# Bring in retrowrite
RUN apt-get -y update && apt-get -y install python-is-python3 python3-pip python3-venv
COPY --from=registry.gitlab.com/grammatech/lifter-eval/retrowrite /retrowrite /retrowrite
COPY --from=registry.gitlab.com/grammatech/lifter-eval/retrowrite /usr/local/lib/python3.8/dist-packages /usr/local/lib/python3.8/dist-packages

#  Make possible to evaluate AFL instrumentation in Zipr
RUN wget http://opensrc.pages.zephyr-software.com/libzafl/libzafl_latest_amd64.deb
RUN dpkg -i libzafl_latest_amd64.deb

# docker client
# COPY --from=docker:dind /usr/local/bin/docker /usr/local/bin/

# Normal run:
# docker run --rm -it -v $(pwd):/lifter-eval lifter-eval
#
# Run with "docker in docker":
# docker run --rm -it -v $(pwd):/lifter-eval --mount type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock registry.gitlab.com/grammatech/lifter-eval /bin/bash
#
# Run with a non-standard local results folder (useful to keep results organized locally):
# docker run --rm -it -v $(pwd):/lifter-eval -v $(pwd)/results-$SUBJECT:/lifter-eval/results registry.gitlab.com/grammatech/lifter-eval

# Pre-Populate shell history with useful command lines
RUN echo 'make -C lifter-eval -k results/\$SUBJECT.{gcc,clang,icx}.{O0,O1,O2,O3,Os,Ofast}.{pie,nopie}.{strip,nostrip}.tool.ext' > /root/.bash_history
