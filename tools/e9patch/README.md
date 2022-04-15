# Limitations

- x86_64 only

# Ubuntu 20 x86_64 binaries

```shell
bin/alternate_make.py --isa x86_64 --os ubuntu20 -- .e9patch.rewritten .e9patch.rewritten.errno
```

# Results

"e9patch.rewritten" transform is rewriting without actual patching (no matched instruction to patch): "e9tool -M 'asm=/non-exinstent-instruction/' -P empty"

| transform                               | rate    | failures |
| ---                                     | ---     | ---      |
| x86_64.ubuntu20.e9patch.rewritten       | 100.00% | 0        |
| x86_64.ubuntu20.e9patch.rewritten.errno | 74.39%  | 610      |