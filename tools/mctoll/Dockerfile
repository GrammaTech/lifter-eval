FROM ubuntu:20.04

RUN apt-get update -y
RUN DEBIAN_FRONTEND=noninteractive apt-get install -y build-essential cmake git ninja-build python3 time

RUN git clone -b master https://github.com/llvm/llvm-project.git
WORKDIR /llvm-project
RUN git clone -b master https://github.com/microsoft/llvm-mctoll.git llvm/tools/llvm-mctoll
RUN git checkout $(grep -E "^commit\\s+[0-9a-f]{40}$" llvm/tools/llvm-mctoll/llvm-project-git-commit-to-use.txt | cut -c 8-)

RUN cmake -S llvm -B build -G "Ninja" -DLLVM_TARGETS_TO_BUILD="X86;ARM" -DLLVM_ENABLE_PROJECTS="clang;lld" -DLLVM_ENABLE_ASSERTIONS=true -DCMAKE_BUILD_TYPE=Release
RUN cmake --build build -- llvm-mctoll
RUN cmake --build build -- clang
RUN cmake --build build -- llc
RUN cmake --build build -- llvm-symbolizer

ENV PATH $PATH:/llvm-project/build/bin
