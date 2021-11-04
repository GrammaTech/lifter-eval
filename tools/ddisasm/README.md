# Ubuntu 20 binaries

Run docker:
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval bash
```

Run rewriting:
```shell
make -k $(cat compilers/list-targets.txt compilers/list-targets-icx.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.rewritten.errno\nresults/\1.nostrip.ddisasm.rewritten.errno|')
```

# Ubuntu 16 binaries

Run docker with host's "results-16" mapped to container's "results". Use "Ubuntu 20" image ("registry.gitlab.com/metis/lifter-eval"):
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval bash
```

Produce `*.ddisasm.S`:
```shell
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.S\nresults/\1.nostrip.ddisasm.S|')
```

Exit docker container and run "Ubuntu 16" image ("registry.gitlab.com/metis/lifter-eval:16"):

```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval:16 bash
```

Produce `*.ddisasm.rewritten`:

```shell
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.ddisasm.rewritten.errno\nresults/\1.nostrip.ddisasm.rewritten.errno|')
```

# Results

Ubuntu 20 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 96.67% | 77       |
| .rewritten        | 72.94% | 625      |
| .rewritten.errno  | 70.39% | 684      |

Ubuntu 16 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 98.16% | 19       |
| .rewritten        | 80.75% | 199      |
| .rewritten.errno  | 72.82% | 281      |
