#!/usr/bin/env python3
from alternate_make import (
    collect_targets, Compiler, binary_name, LLVMObfuscation, Optimization,
    Platform)

def dump_targets(file_name, platform: Platform, compilers, flags=Optimization):
    targets = collect_targets(platform, compilers=compilers, flags=flags)[0]
    print(f"generating '{file_name}'...")
    with open(file_name, "w") as f:
        for t in targets:
            print(binary_name(t), file=f)

dump_targets("list-targets.txt",
             Platform.ubuntu20_x64, [Compiler.gcc, Compiler.clang])
dump_targets("list-targets-icx.txt",
             Platform.ubuntu20_x64, [Compiler.icx])
dump_targets("list-targets-16.txt",
             Platform.ubuntu16_x64, [Compiler.gcc, Compiler.clang])
dump_targets("list-targets-ollvm.txt",
             Platform.ubuntu20_x64, [Compiler.clang], LLVMObfuscation)
dump_targets("list-targets-arm64.txt",
             Platform.ubuntu20_arm64, [Compiler.gcc, Compiler.clang])
print("OK!")