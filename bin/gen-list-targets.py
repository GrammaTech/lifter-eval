#!/usr/bin/env python3
from alternate_make import collect_targets, Compiler, binary_name

for file_name, ubuntu16, icx in [
        ("list-targets.txt",     False, False),
        ("list-targets-icx.txt", False, True),
        ("list-targets-16.txt",  True, False)]:
    compilers = [Compiler.icx] if icx else [Compiler.gcc, Compiler.clang]
    targets = collect_targets(ubuntu16, compilers=compilers)[0]
    print(f"generating '{file_name}'...")
    with open(file_name, "w") as f:
        f.write("\n".join(map(binary_name, targets)))
print("OK!")