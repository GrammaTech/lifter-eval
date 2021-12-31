# Building

x64 version only, fails to build for arm64 ("docker buildx build --platform linux/arm64").

Run docker:
```shell
docker run --rm -it -w /lifter-eval -v $(pwd):/lifter-eval registry.gitlab.com/metis/lifter-eval/ollvm bash
```

Run make:
```shell
make $(sed 's|^|results/|' compilers/list-targets-ollvm.txt)
```