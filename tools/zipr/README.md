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
make $(cat compilers/list-targets.txt compilers/list-targets-icx.txt compilers/list-targets-ollvm.txt | sed -E 's|(.+).elf|results/\1.strip.zipr.rewritten\nresults/\1.nostrip.zipr.rewritten|')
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
make $(cat compilers/list-targets-16.txt | sed -E 's|(.+).elf|results/\1.strip.zipr.rewritten\nresults/\1.nostrip.zipr.rewritten|')
```
