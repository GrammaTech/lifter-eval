#!/usr/bin/env python3
from alternate_make import (
    collect_targets, Compiler, binary_name, LLVMObfuscation, Optimization)

def dump_targets(file_name, compilers, flags=Optimization, ubuntu16=False):
    targets = collect_targets(
        ubuntu16=ubuntu16, compilers=compilers, flags=flags)[0]
    print(f"generating '{file_name}'...")
    with open(file_name, "w") as f:
        for t in targets:
            print(binary_name(t), file=f)

dump_targets("list-targets.txt",        [Compiler.gcc, Compiler.clang])
dump_targets("list-targets-icx.txt",    [Compiler.icx])
dump_targets("list-targets-16.txt",     [Compiler.gcc, Compiler.clang],
             ubuntu16=True)
dump_targets("list-targets-ollvm.txt",  [Compiler.clang], LLVMObfuscation)
print("OK!")