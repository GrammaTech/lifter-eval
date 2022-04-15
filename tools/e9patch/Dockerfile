FROM registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20

RUN apt update -y && apt install -y xxd
RUN git clone https://github.com/GJDuck/e9patch.git
RUN cd e9patch && ./build.sh

ENV PATH=${PATH}:/e9patch