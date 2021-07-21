- Build docker image:
    ```shell
    docker build --progress plain -t docker.grammatech.com/metis/lifter-eval/mctoll .
    ```

- Lift a binary to LLVM text bitcode:
    ```shell
    docker run --rm -v $(pwd):/gt -w /gt docker.grammatech.com/metis/lifter-eval/mctoll llvm-mctoll -d --include-files="/usr/include/stdio.h" -o <output>.ll <input binary>
    ```

- Reassemble LLVM text bitcode:
    ```shell
    docker run --rm -v $(pwd):/gt -w /gt docker.grammatech.com/metis/lifter-eval/mctoll clang -o <output binary> <input>.ll
    ```
