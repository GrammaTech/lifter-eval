#!/usr/bin/env python3
from alternate_make import (
    collect_targets, Compiler, binary_name, ISA, LLVMObfuscation, Optimization,
    OS)

def dump_targets(file_name, isa: ISA, os: OS, compilers, flags=Optimization):
    targets = collect_targets([isa], [os], compilers=compilers, flags=flags)[0]
    print(f"generating '{file_name}'...")
    with open(file_name, "w") as f:
        for t in targets:
            print(binary_name(t), file=f)

dump_targets("list-targets.txt",
             ISA.x64, OS.ubuntu20, [Compiler.gcc, Compiler.clang])
dump_targets("list-targets-icx.txt",
             ISA.x64, OS.ubuntu20, [Compiler.icx])
dump_targets("list-targets-16.txt",
             ISA.x64, OS.ubuntu16, [Compiler.gcc, Compiler.clang])
dump_targets("list-targets-ollvm.txt",
             ISA.x64, OS.ubuntu20, [Compiler.clang], LLVMObfuscation)
dump_targets("list-targets-arm64.txt",
             ISA.arm64, OS.ubuntu20, [Compiler.gcc, Compiler.clang])
print("OK!")