# Ubuntu 20 binaries

Run docker:
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval/zipr-bin:latest iagree
```

Prepare environment:
```shell
sudo apt install time
sudo chown zuser .
sudo chown zuser results
```

Produce `*.zipr.rewritten`:
```
make -k $(cat compilers/list-targets.txt compilers/list-targets-icx.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.zipr.rewritten\nresults/\1.nostrip.zipr.rewritten|')
```

Exit docker container and run "Ubuntu 20" image ("registry.gitlab.com/metis/lifter-eval"):
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval bash
```

Run smoke tests for the rewritten binaries:
```
make -k $(cat compilers/list-targets.txt compilers/list-targets-icx.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.zipr.rewritten.errno\nresults/\1.nostrip.zipr.rewritten.errno|')
```


# Ubuntu 16 binaries

Run docker with host's "results-16" mapped to container's "results".
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval/zipr-bin:latest iagree
```

Prepare environment (the same as for Ubuntu 20):
```shell
sudo apt install time
sudo chown zuser .
sudo chown zuser results
```

Produce `*.zipr.rewritten`:
```
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.zipr.rewritten\nresults/\1.nostrip.zipr.rewritten.errno|')
```

Exit docker container and run "Ubuntu 16" image ("registry.gitlab.com/metis/lifter-eval:16"):

```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval results-16:/lifter-eval/results registry.gitlab.com/metis/lifter-eval:16 bash
```

Run smoke tests for the rewritten binaries:
```
make -k $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.zipr.rewritten.errno\nresults/\1.nostrip.zipr.rewritten.errno|')
```

# Results

Ubuntu 20 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .rewritten        | 92.03% | 184      |
| .rewritten.errno  | 76.58% | 541      |

Ubuntu 16 binaries
| transform         | rate   | failures | 
| ---               | ---    | ---      |
| .rewritten        | 86.46% | 178      |
| .rewritten.errno  | 73.69% | 272      |
