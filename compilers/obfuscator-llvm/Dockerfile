# docker build -t registry.gitlab.com/metis/lifter-eval/obfuscator-llvm .

FROM ubuntu:20.04

RUN apt update -y \
 && DEBIAN_FRONTEND=noninteractive \
    apt install -y build-essential cmake git python3

RUN cd / \
 && git clone -b llvm-4.0 https://github.com/obfuscator-llvm/obfuscator.git \
 && sed -i \
        -e 's/ThenGen = \[&D, &CGF, Device]/ThenGen = [\&D, Device]/' \
        -e 's/BeginThenGen = \[&D, &CGF, Device/BeginThenGen = [\&D, Device/' \
        -e 's/EndThenGen = \[&CGF, Device/EndThenGen = [Device/' \
        /obfuscator/tools/clang/lib/CodeGen/CGOpenMPRuntime.cpp \
 && sed -i \
        -e 's/std::vector<char>> readMem/std::vector<uint8_t>> readMem/' \
        /obfuscator/include/llvm/ExecutionEngine/Orc/OrcRemoteTargetClient.h

# -DLLVM_INCLUDE_TESTS=OFF sidesteps this error:
#    add_custom_target cannot create target "check-llvm-bindings-ocaml"
#    because another target with the same name already exists
#
# make -j7 takes ~30 minutes
# Alt: cmake --build . --target install
RUN mkdir /build \
 && cd /build \
 && cmake -DCMAKE_BUILD_TYPE=Release -DLLVM_INCLUDE_TESTS=OFF /obfuscator \
 && make -j7 install
