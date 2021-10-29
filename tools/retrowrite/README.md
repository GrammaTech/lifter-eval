# Limitations

- `pie` binaries only
- non-stripped binaries only
- `.so` are not supported (fails with no "main" symbol found)

# Running

"registry.gitlab.com/metis/lifter-eval" and "registry.gitlab.com/metis/lifter-eval/retrowrite" images were rebuilt with "retrowrite" repo at 48994904c098a047665a160b9b17656dbb2a4e0d.

## Ubuntu 20:

Run docker:
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval bash
```

Run rewriting:
```shell: 
make -k $(cat compilers/list-targets.txt compilers/list-targets-icx.txt compilers/list-targets-ollvm.txt | grep \\.pie | sed -E 's|(.+).elf|results/\1.nostrip.retrowrite.rewritten.errno|')
```

## Ubuntu 16:

Run docker with host's "results-16" mapped to container's "results". Use "Ubuntu 20" image ("registry.gitlab.com/metis/lifter-eval"):
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval bash
```

Produce `*.retrowrite.S`:
```shell
make -k $(grep \\.pie compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.nostrip.retrowrite.S|')
```

Exit docker container and run "Ubuntu 16" image ("registry.gitlab.com/metis/lifter-eval:16"):

```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval:16 bash
```

Produce `*.retrowrite.rewritten.errno`:

```shell
make -k $(grep \\.pie compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.nostrip.retrowrite.rewritten.errno|')
```

# Results

Only `pie` and non-stripped binaries were included.

Ubuntu 20 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 86.53% | 87       |
| .rewritten        | 31.73% | 441      |
| .rewritten.errno  | 23.84% | 492      |

Ubuntu 16 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .S                | 89.24% | 31       |
| .rewritten        | 44.79% | 159      |
| .rewritten.errno  | 40.28% | 172      |
