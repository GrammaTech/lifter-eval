- Build docker image:
    ```shell
    docker build --progress plain -t docker.grammatech.com/metis/lifter-eval/mcsema .
    ```

- Lift a binary to LLVM bitcode:
    ```shell
    docker run --rm -v $(pwd):/gt -w /gt docker.grammatech.com/metis/lifter-eval/mcsema lift.py <input binary> <output>.bc
    ```

    Add `--pie` option for pie binaries.


- Reassemble LLVM bitcode:
    ```shell
     docker run --rm -v $(pwd):/gt -w /gt docker.grammatech.com/metis/lifter-eval/mcsema reassemble.py <input>.bc <output binary>
    ```

    Add `--pie` option for pie binaries.
