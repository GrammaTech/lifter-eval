# Ubuntu 20 binaries

Run docker:
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval bash
```

Dissassemble the binaries (produce "*.ddisasm.S" and "*.ddisasm.att.S"):
```shell
make -k $(cat compilers/list-targets.txt compilers/list-targets-icx.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.S\nresults/\1.nostrip.ddisasm.S\nresults/\1.strip.ddisasm.att.S\nresults/\1.nostrip.ddisasm.att.S|')
```

Rewrite the gcc/clang binaries and run the smoke tests:
```shell
make -k $(cat compilers/list-targets.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.rewritten.errno\nresults/\1.nostrip.ddisasm.rewritten.errno|')
```

Run AFL transform and smoke test AFL instrumentation (make sure to produce "*.ddisasm.att.S" first):
```shell
make -k $(cat compilers/list-targets.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.afl.errno\nresults/\1.nostrip.ddisasm.afl.errno|')
```

Exit docker container and run "icx" image ("registry.gitlab.com/metis/lifter-eval/icx"):
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval/icx bash
```

Rewrite the icx binaries and run the smoke tests:
```shell
make -k $(cat compilers/list-targets-icx.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.rewritten.errno\nresults/\1.nostrip.ddisasm.rewritten.errno|')
```

Run AFL transform and smoke test AFL instrumentation (make sure to produce "*.ddisasm.att.S" first):
```shell
make -k $(cat compilers/list-targets-icx.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.afl.errno\nresults/\1.nostrip.ddisasm.afl.errno|')
```

# Ubuntu 16 binaries

Run docker with host's "results-16" mapped to container's "results". Use "Ubuntu 20" image ("registry.gitlab.com/metis/lifter-eval"):
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval bash
```

Dissassemble the binaries (produce "*.ddisasm.S" and "*.ddisasm.att.S"):
```shell
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.S\nresults/\1.nostrip.ddisasm.S\nresults/\1.strip.ddisasm.att.S\nresults/\1.nostrip.ddisasm.att.S|')
```

Exit docker container and run "Ubuntu 16" image ("registry.gitlab.com/metis/lifter-eval:16"):

```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval:16 bash
```

Rewrite the binaries and run the smoke tests:

```shell
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.rewritten.errno\nresults/\1.nostrip.ddisasm.rewritten.errno|')
```

Run AFL transform and smoke test AFL instrumentation (make sure to produce "*.ddisasm.att.S" first):
```shell
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.afl.errno\nresults/\1.nostrip.ddisasm.afl.errno|')
```

# Results

Ubuntu 20 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 98.66% | 31       |
| .rewritten        | 87.45% | 290      |
| .rewritten.errno  | 83.81% | 374      |
| .att.S            | 98.48% | 35       |
| .afl              | 89.22% | 249      |
| .afl.errno        | 72.47% | 636      |

Ubuntu 16 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 97.00% | 31       |
| .rewritten        | 92.07% | 82       |
| .rewritten.errno  | 89.46% | 109      |
| .att.S            | 97.20% | 29       |
| .afl              | 92.75% | 75       |
| .afl.errno        | 64.80% | 364      |
