FROM registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20

RUN apt update -y && apt install -y graphviz-dev pkg-config
RUN pip3 install https://github.com/revng/revng-orchestra/archive/master.zip
RUN git clone https://github.com/revng/orchestra
WORKDIR /orchestra
RUN orc components && .orchestra/ci/install-dependencies.sh && (orc update || true)
RUN orc install revng && orc configure revng && orc shell -c revng ninja revng-all-binaries

