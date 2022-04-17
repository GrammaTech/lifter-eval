FROM registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20

RUN apt update -y && apt install -y xxd

# Build e9afl and e9patch, put e9patch where e9afl expects it
ARG E9AFL_ROOT=/e9afl
RUN git clone https://github.com/GJDuck/e9afl.git ${E9AFL_ROOT}
ARG E9PATCH_VERSION=889a412ecdbf072d3626b1cc44e59439b030157c
ARG E9PATCH_ROOT=${E9AFL_ROOT}/e9patch-${E9PATCH_VERSION} # see e9afl/build.sh
RUN git clone https://github.com/GJDuck/e9patch.git ${E9PATCH_ROOT}
RUN cd ${E9PATCH_ROOT} && git checkout ${E9PATCH_VERSION} && ./build.sh
RUN cd ${E9AFL_ROOT} && ./build.sh

ENV PATH=${PATH}:${E9PATCH_ROOT}:${E9AFL_ROOT}