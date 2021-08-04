---
title: Preliminary Analysis
author: METIS Evaluation Team
---


# Executive Summary
Initially we are only focused on the tools which are capable of
producing new binaries (i.e., the binary rewriters).  This excludes
the binary analysis platforms [Angr][], [BAP][], [Ghidra][],
[Radare2][], and [Pharos][] which do not include functionality to
produce new binaries.

These initial results include three rewriters which produce
intermediate assembler ([ddisasm][], [Retrowrite][], and
[Uroboros][]), two which produce modified binaries directly
([Egalito][], and [Zipr][]), and two which produce intermediate LLVM
([McSema][], and [llvm-mctoll][]).


Using the methodology described in §[Methodology](#methodology), we
evaluate the tools based on:

- *Breadth* of support for multiple operating systems, file formats,
  and (Instruction Set Architectures) ISAs (see §[Breadth](#breadth)).
- *Robustness* of rewriting of x64 ELF binaries; the only OS, file
  format, ISA combination supported by all tools (see §[Breadth](#breadth)).
- *Functionality* of rewritten binaries.
- *Efficiency* of rewritten binaries.
- *Performance* of the binary rewriting tool itself.

Based on these criteria we recommend... 

In each of the above criteria it performs ... relative to the other tools:

- *Breadth*
- *Robustness*
- *Functionality*
- *Efficiency*
- *Performance*


# Methodology
1. For every member of the [Subjects](subjects) corpus:

2. Compile on an x64 Linux machine with each of the following
   compilers using each of the following flags.  All programs compiled
   as both position independent and position dependent code.

    - **compilers**: clang, gcc, icx
    - **flags**: O0, O1, O2, O3, Os, Ofast

3. Lift each binary to LLVM/ASM/IR with every member of the
 [Tools](tools) corpus.  This will result in an LLVM/ASM/IR corpus.

4. Re-assemble and link every IR (raw and transformed) in the corpus to a new binary.

    1. Reassemble and re-link the IR to a new binary.

    3. Evaluate the following properties of the new binary as compared to the original.

        - **functionality** measured using a trivial test of ability
          to minimally execute (e.g., printing the output to `--help`
          or `--version`) without segfault.  Although this is not
          sufficient to prove quality rewriting it is sufficient to
          identify the instances where rewriting failed terribly.
        - **efficiency**:
            - **filesize** as measured using [Bloaty][].
            - **runtime** as measured running over the binary's test suite
              using the `/usr/bin/time` command on a quiescent system.
            - **memory highwater mark** as measured running over the
              binary's test suite using the `/usr/bin/time` command on a
              quiescent system.

[Bloaty]: https://github.com/google/bloaty

# Results

## Breadth
| Tool       | x86-64 Linux/ELF | x86-32 Linux/ELF | x86-64 Windows/PE | ARM64 Linux/Elf | ARM32 Linux/ELF | Mips64 Linux/Elf | Mips32 Linux/Elf | PPC64 Linux/Elf | PPC32 Linux/Elf |
|------------|------------------|------------------|-------------------|-----------------|-----------------|------------------|------------------|-----------------|-----------------|
| DDisasm    | ✓                | ✓                | ✓                 | ✓               | ✓               | ✘                | ✓                | ✘               | ✘               |
| Zipr       | ✓                | ✓                | ✓                 | ✓               | ✓               | ✓                | ✓                | ✓               | ✓               |
| Uroboros   | ✓                | ✓                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| Egalito    | ✓                | ✘                | ✘                 | ✓               | ✘               | ✘                | ✘                | ✘               | ✘               |
| Retrowrite | ✓                | ✘                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| McSema     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| McToll     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |

## Robustness

## Functionality

## Efficiency

## Performance

```shell
for file in lifter-eval/results/hello.*.rewritten;do $file; echo $? > ./lifter-eval/results/$(basename $file .rewritten).errno; done
for file in lifter-eval/results/nginx.*.rewritten;do $file -h; echo $? > ./lifter-eval/results/$(basename $file .rewritten).errno; done
for file in lifter-eval/results/sqlite.*.rewritten;do $file --version; echo $? > ./lifter-eval/results/$(basename $file .rewritten).errno; done
```


```shell
./list.sh -s ddisasm retrowrite zipr mctoll mcsema|tee >(column -t > ~/Desktop/lifter-eval-2021-07-23-size.txt)

awk 'NR==FNR {h[$1] = $0; next} {print $1, h[$1]}' ~/Desktop/lifter/lifter-eval-2021-07-23-size.txt by-size.txt|sed 's/∅/0/g' > ~/Desktop/size-by-size.data
```

```gnuplot
set terminal svg size 1800,600
set output '/Users/eschulte/Desktop/size-by-size.svg'
set title 'Rewritten Binary File Size by Original Binary Size'
set xtics font ", 4"
set xtics rotate by 45 right
set style data points

plot '/Users/eschulte/Desktop/size-by-size.data' using 3:xticlabel(1) title 'ddisasm', '' using 4 title 'retrowrite', '' using 5 title 'zipr', '' using 6 title 'mctoll', '' using 7 title 'mcsema' ps 0.25
```

[RetDec]: https://retdec.com
[llvm-mctoll]: https://github.com/microsoft/llvm-mctoll
[Radare2]: https://en.wikipedia.org/wiki/Radare2
[ddisasm]: https://github.com/grammatech/ddisasm
[Egalito]: https://egalito.org
[Retrowrite]: https://github.com/HexHive/retrowrite
[Ghidra]: https://ghidra.re
[Angr]: http://angr.io/
[Anvill]: https://github.com/lifting-bits/anvill
[BAP]: https://github.com/BinaryAnalysisPlatform/bap
[BinRec]: https://www.ics.uci.edu/~dabrowsa/altinaydabrowski-eurosys20-binrec.pdf
[Binary Ninja]: https://binary.ninja/
[Bistro]: http://citeseerx.ist.psu.edu/viewdoc/download?doi=10.1.1.309.105&rep=rep1&type=pdf
[Diablo]: http://diablo.elis.ugent.be/
[EEL]: http://pages.cs.wisc.edu/~larus/eel.html
[Zipr/Zafl]: https://git.zephyr-software.com/opensrc
[IRDB-examples]: https://git.zephyr-software.com/opensrc/irdb-cookbook-examples
[Macaw]: https://github.com/GaloisInc/macaw
[McSema]: https://github.com/trailofbits/mcsema
[mctoll]: https://github.com/microsoft/llvm-mctoll
[psi]: http://seclab.cs.stonybrook.edu/seclab/pubs/vee14.pdf
[Pharos]: https://github.com/cmu-sei/pharos
[Reins]: https://www.utdallas.edu/~zhiqiang.lin/file/ACSAC12.pdf
[Remill]: https://github.com/lifting-bits/remill
[RetDec]: https://retdec.com/
[SecondWrite]: https://www.researchgate.net/profile/Matthew_Smithson/publication/257028163_Static_Binary_Rewriting_without_Supplemental_Information_Overcoming_the_Tradeoff_between_Coverage_and_Correctness/links/00b4952439bc3c2d75000000.pdf
[Shuffler]: https://www.usenix.org/system/files/conference/osdi16/osdi16-williams-king.pdf
[Uroboros]: https://github.com/s3team/uroboros
[multiverse]: https://github.com/utds3lab/multiverse
