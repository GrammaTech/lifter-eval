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

# Bring in bloaty
COPY --from=bloaty /usr/local/bin/bloaty /usr/local/bin/bloaty

########################################################################
## Tools

# Bring in retrowrite
RUN apt-get -y update && apt-get -y install python-is-python3 python3-pip python3-venv
COPY --from=registry.gitlab.com/grammatech/lifter-eval/retrowrite /retrowrite /retrowrite
COPY --from=registry.gitlab.com/grammatech/lifter-eval/retrowrite /usr/local/lib/python3.8/dist-packages /usr/local/lib/python3.8/dist-packages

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
