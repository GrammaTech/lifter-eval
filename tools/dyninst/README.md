# Source code
- "null_rewrite" is a tool based on "dyninst" that just loads a binary and writes it back.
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