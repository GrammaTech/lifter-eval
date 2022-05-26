# Limitations
- x86 (32- and 64-bits) only
- x86 "pie" binaries can be rewritten but most of them fail the smoke-test (only 6 binaries pass)
- x86 AFL transform using "afl-dyninst" does not work: "error while loading shared libraries: unexpected reloc type 0xe3"

# Source code
- "null_rewrite" is a tool created specifically for this evaluation, it is based on "dyninst" and just loads a binary and writes it back.
- "docker/Dockerfile" is a slightly modified version of "https://github.com/dyninst/dyninst.git", it builds "dyninst" itself + "null_rewrite"

# Build docker image

```shell
docker build -f tools/dyninst/docker/Dockerfile -t registry.gitlab.com/grammatech/lifter-eval/dyninst tools/dyninst
```
# Results
- no AFL transform out of the box

| transform                               | rate    | failures |
| ---                                     | ---     | ---      |
| x86_64.ubuntu20.dyninst.rewritten       | 99.16%  | 20       |
| x86_64.ubuntu20.dyninst.rewritten.errno | 72.75%  | 649      |
| x86_64.ubuntu16.dyninst.rewritten       | 99.61%  | 4        |
| x86_64.ubuntu16.dyninst.rewritten.errno | 86.17%  | 143      |
| x86_64.ubuntu16.dyninst.afl             | 95.07%  | 51       |
| x86_64.ubuntu16.dyninst.afl.errno       | 72.05%  | 289      |
| x86_64.ubuntu20.dyninst.afl             | 45.97%  | 1287     |
| x86_64.ubuntu20.dyninst.afl.errno       | 30.23%  | 1662     |
| x86.ubuntu20.dyninst.rewritten          | 95.89%  | 52       |
| x86.ubuntu20.dyninst.rewritten.errno    | 44.15%  | 706      |
