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
| .S                | 96.67% | 77       |
| .rewritten        | 83.42% | 383      |
| .rewritten.errno  | 81.00% | 439      |
| .att.S            | 93.16% | 158      |
| .afl              | 82.42% | 406      |
| .afl.errno        | 54.98% | 1040     |

Ubuntu 16 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 96.62% | 35       |
| .rewritten        | 90.43% | 99       |
| .rewritten.errno  | 89.36% | 110      |
| .att.S            | 96.32% | 38       |
| .afl              | 84.91% | 156      |
| .afl.errno        | 52.80% | 488      |
