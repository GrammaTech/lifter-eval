---
title: DRAFT Binary Lifter Evaluation
author: METIS Evaluation Team
date: 2022-01-01
---
<!-- pandoc -s lifter-eval.md --defaults defaults.yaml --self-contained -o lifter-eval.html;open lifter-eval.html -->

<center><span style="color:red;">**DRAFT**</span></center>

<!-- Abstract -->

Binary rewriting gives software developers and consumers the ability
to modify both their own and third-party software for configuration,
customization, optimization, and security.  The practical limitations
of tools that support binary rewriting have prohibited widespread
adoption of these workflows.  Despite their controlling importance in
the adoption of binary rewriting these practical limitations are often
glossed over in academic publications in this field.  To address this
oversight we collect 10 popular binary rewriting tools and assess
their *generality* across a broad range of classes of original
binaries and the *reliability* of the functionality of the resulting
rewritten binaries.

The goal of this broad evaluation is to provide a *state of the
practice* for binary rewriting which we hope will both inform
potential real world application of binary rewriting and set a shared
context for future research in this area.  The binary rewriters and
the evaluation infrastructure itself are all freely available
open-source software.[^lifter-eval]

[^lifter-eval]: https://gitlab.com/GrammaTech/lifter-eval

# Introduction

With President Binden's 2021 executive order on cyber security
[@eo20210512] there is an increased demand for secure software
development (DevSecOps) and deployment.  In both cases the software
supply chain often includes binary-only libraries and executables.
Applying security controls to these binaries -- e.g. instrumentation
to enable gray-box dynamic software testing, optimization to meet size
weight and power (SWAP) constraints, configuration and reduction, or
cyber hardening -- requires binary rewriting.  In order for binary
rewriting to be viable solution in these cases the underlying tools
must be *general* able to be applied and *reliable* producing
functional rewritten binaries.  In this work we only review *static*
binary rewriting tools ignoring dynamic binary instrumentation and
rewriting tools [@luk2005pin;@Dyninst] which have achieved more
widespread use but whose runtime harnesses and overhead often make
them impractical for the development and deployment scenarios
considered by this work.

<!-- Figure on software supply chain showing binary libraries and executables and potential binary rewriting cut-points. -->

A surfeit of recent research into the application of binary rewriting
to these varied use cases including instrumentation
[@romer1997instrumentation;@PSI;@pebil;@williams2020egalito;@dinesh2019retrowrite],
optimization
[@romer1997instrumentation;@schwarz2001plto;@diablo;@tilevich2005binary;@williams2020egalito],
configuration and reduction [@qian2019razor], and cyber hardening
[@bincfi;@secondwrite;@reins]; demonstrates a wide and largely
under-emphasized variance in the *generality* and *reliability* of the
underlying tools and techniques.  Many publications very briefly
mention large gaps in generality such as applicability only to
binaries with relocation information
[@williams2020egalito;@dinesh2019retrowrite], or with symbols
[@williams2020egalito;@dinesh2019retrowrite] -- none of which are the
norm for commercial off the shelf (COTS) software.  Similarly, most
tools support only a single file format or instruction set
architecture (ISA).

<!--

Many research efforts explicitly address the disambiguation of code
and data
[@secondwrite;@wartell2014shingled;@uroboros;@speculative2016;@superset;@ramblr;@probabilistic;@ddisasm].
However, this problem is largely non-existent in Linux binaries and
even when done correctly this single analysis is only one of many
required analysis for reliable binary rewriting.

-->

There has been significant research seeking to evaluate the quality of
binary lifters and disassemblers [@meng2016binary;@andriesse2016].
However, this work typically focuses on *depth* achieving near
complete thorough measurement of binary analysis accuracy in a small
pool of binaries.  The difficulties implicit in a truly thorough
analysis limits the breadth of this prior work to small numbers of
binaries or to specific classes of binaries.  By contrast, this
evaluation focuses on *breadth* of inputs to directly address
*generality* and explicitly measures the functionality of rewritten
results to directly address *reliability*.

In this report we review related work evaluating binary analysis and
transformation tools §@sec:background.  We then describe our the
experimental methodology used in our review to access the generality
and reliability of existing tools §@sec:methodology.  We present our
experimental results §@sec:experimental-results.  Finally we conclude
with a summary of the state of the art in binary rewriting and of the
options for potential consumers of these tools in software development
or deployment scenarios in §@sec:conclusion.

# Background

## Binary Rewriters

**Direct rewriting**.  Zipr [@hiser2014framework] lifts a binary into
a intermediate representation data base (IRDB) [@irdb].
Transformations may then be applied to the IR in this form.  The IRDB
may be directly written to a binary executable on disk.  Similarly
Egalito [@williams2020egalito] lifts a binary into an intermediate
representation (IR), provides an API for transforming this IR, and
provides support for writing this IR back to disk.  Egalito side-steps
many difficult binary analysis tasks by requiring full relocation and
symbol information be present in the original binary.

**Reassemblable disassemblers**. Uroboros [@uroboros] (now superseded
by the Phoenix[^phoenix] reassemblable decompiler) was the first
reassemblable disassembler to emit assembly code that could be
reassembled.  Retrowrite [@dinesh2019retrowrite] also emits assembly
code that can be reassembled.  Retrowrite side-steps many difficult
binary analysis tasks by requiring full relocation and symbol
information be present in the original binary.  DDisasm [@ddisasm] can
also emit assembly code that can be reassembled.

[^phoenix]: https://github.com/s3team/phoenix

**LLVM rewriting**.  SecondWrite [@secondwrite] was the first tool to
lift binary executables to LLVM.  More recently Mcsema [@mcsema] has
become the predominant binary rewriting tool to use LLVM as an
intermediate representation.  Although LLVM provides a large user
community, many optimization passes, many hardening passes, and many
analysis passes there are two properties of LLVM that make it a
difficult language for lifters to target.  First, represents data as
*typed* data makes a difficult binary analysis (type analysis)
required leaving many tools to *emulate* memory with a large array of
bytes and similarly emulate the stack and stack maintenance around
function calls.  This leads to baroque and inefficient rewritten
binaries and to structures that limit the utility of many existing
LLVM passes.  Second, LLVM represents code in static single assignment
(SSA) form.  This leads to a loss of specificity as to the concrete
machine code instructions used in an original binary.

## Binary Rewriter Evaluations

There have been numerous previous evaluations of tools for binary
analysis, lifting, and rewriting.  *However*, the evaluation presented
herein is distinguished by our focus on *breadth* across many large
real-world programs and a relatively shallow rewriting focused
evaluation across this large breadth.  By contrast much previous work
focuses primarily on deep evaluations of analysis over a relatively
small pool of benchmark subject programs.

> TODO: Brief descriptions of the following previous evaluations.

- [Mcsema: comparison with other machine code to llvm bitcode lifters](https://github.com/lifting-bits/mcsema#comparison-with-other-machine-code-to-llvm-bitcode-lifters)
- [SoK: All You Ever Wanted to Know About x86/x64 Binary Disassembly But Were Afraid to Ask](https://arxiv.org/abs/2007.14266)
- [On the Generation of Disassembly Ground Truth and the Evaluation of Disassemblers](https://dl.acm.org/doi/10.1145/3411502.3418429)
  - [https://github.com/pangine](https://github.com/pangine)
  - [https://github.com/pangine/disasm-benchmark](https://github.com/pangine/disasm-benchmark)
- Scalable Validation of Binary Lifters

## Binary Rewriting Workflows

The following workflows are examples of the applications of binary
rewriting in a secure software development (DevSecOps) environment or
in end user software deployment.

Fuzz Testing
:   Static instrumentation provides for more performant fuzz testing
    than alternatives.  Many binary rewriting tools have used AFL++ as
    a motivating use case.  The AFL++ page on "Fuzzing binary-only
    programs"[^afl-plus-plus-binary-only] provides clear-eyed
    assessments of practical utility of many of the available static
    binary rewriting options.

Hardening
:   Binary rewriting may be used to add control flow protections such
    as CFI around indirect control flow in binaries and to add memory
    protections around indirect memory access in binaries.

Debloating
:   Debloating a binary is the process of removing unused code and
    data.  Reducing a binary reduces the attack surface effectively
    securing the binary.  There can also be performance benefits from
    binary reduction.

Configuration and Customization
:   In addition to removing unwanted functionality in some environment
    it may be useful to "hard code" critical configurations as part of
    the software deployment process.

Optimization
:   Optimization of binaries through binary rewriting is popular with
    approaches ranging from link time optimization (LTO) to end-user
    work load specific profile guided optimization (PGO) to larger
    scale program refactorings.

[^afl-plus-plus-binary-only]: https://aflplus.plus/docs/binaryonly_fuzzing/#mcsema

# Methodology
The results presented herein were collected using the following
experimental methodology.  The infrastructure used to run this
experiment is available at the following open repository.[^repo]

[^repo]: https://GitLab.com/GrammaTech/lifter-eval

## Corpus construction

1. For every program in our corpus of [subject programs](#subjects) we
   do the following and aggregate results across all programs:

2. Linux programs, are compiled with a wide breadth of compilers and
   flags (listed below) too reflect the diversity of compilers used in
   real world practice on Linux systems.  Windows binaries are
   typically only compiled with the MS Visual Studio again to reflect
   common practice and limit our evaluation to binaries that are
   characteristic of what users may encounter in the real world.
   (E.g., artificially compiling windows programs with Linux compilers
   under mingw is unlikely to provide robustness information relevant
   to real world binary rewriting use cases.)

   On Linux all programs are compiled using each of the following
   compilers using each of the following flags.  All programs are
   compiled as both position independent and position dependent code.

    - **compilers**: clang[^clang], gcc[^gcc], icx[^icx], OLLVM[^OLLVM]
    - **optimization flags**: O0, O1, O2, O3, Os, Ofast
    - **obfuscator-llvm (OLLVM) flags**:
       - `clang -mllvm -fla` (control-flow flattening)
       - `clang -mllvm -sub` (instruction substitution)
       - `clang -mllvm -bcf -mllvm [-bcf_prob=100]`
         (bogus control flow; probability=100% means insert always, default 30%)

    These programs are build on Intel x64, ia32, and ARM64 systems.
    The resulting benchmark corpus is available pre-built in archives
    stored directly in the repository using git large file storage
    (LFS).[^repo]

[^clang]: https://clang.llvm.org
[^gcc]: https://gcc.gnu.org
[^icx]: https://www.intel.com/content/www/us/en/developer/articles/release-notes/oneapi-c-compiler-release-notes.html
[^OLLVM]: https://github.com/obfuscator-llvm/obfuscator/wiki

3. Every subject program is then run through every one of the binary
   analysis and rewriting [tools](lifters/tools) included in the
   evaluation.  At this point the method of evaluation splits for
   binary rewriting tools and 

## Binary Rewriting Evaluation
1. For each tool and subject program combination we rewrite the
   subject program using the tool.  We apply two rewrites both of
   which are supported by every rewriting tool included in our
   evaluation:
   1. **NOP**: This is the "null" transform in which we lift and then
      rewrite without applying any modification to the program.
   2. **AFL**: Every rewriting tool provides a transformation to add
      AFL instrumentation (i.e. `afl-gcc`).

2. Evaluate the following properties of the new binaries as compared
   to the original:

    - **filesize** as measured using [Bloaty][].
    - **smoke test** running a trivial program invocation (either
      `--help` or `--version`) to check if minimal program
      functionality is preserved.

3. For those programs with available test suites we also assess the
   following:
    - **Functionality** measured as functional equivalence
      (identical passes and failures) against the binary's test
      suite.
    - **Runtime** as measured running over the binary's test suite
      using the `/usr/bin/time` command on a quiescent system.
    - **Memory highwater mark** as measured running over the
      binary's test suite using the `/usr/bin/time` command on a
      quiescent system.

[Bloaty]: https://github.com/google/bloaty

## Binary Analysis Evaluation
For every tool we will compare the following to a [ground
truth](#ground-truth):
- Symbolization (lifter-eval#22)
- Code vs. Data (lifter-eval#23)
- Function Boundary (lifter-eval#24)
- Control Flow Graph similarity (see [River Loop
  Security](https://www.riverloopsecurity.com) CFG similarity)
  (lifter-eval#25)
- Data Dependence Graph similarity (i.e., "cross references")
  (lifter-eval#26)

## Subject Programs

Focus on real world programs.  Corpus selected by two different DoD PMs.

Table: Subject programs taken from lists compiled by DoD program managers.  The "source" field indicates which of the two sources initially suggested each subject program as either an ONR PM or a DARPA PM.  The `hello` program is a simple hello world program which was not recommended in any context but provides an example simplest possible program.

| Source | Program                   | Status |
|--------|---------------------------|--------|
|        | hello                     |        |
| ONR    | VLC media player[^VLC]    |        |
| ONR    | Libreoffice[^Libreoffice] |        |
| ONR    | ssh[^ssh]                 |        |
| ONR    | calculator[^calculator]   |        |
| ONR    | postfix[^postfix]         |        |
| ONR    | zip[^zip]                 |        |
| ONR    | PDF (Evince)[^PDF]        |        |
| ONR    | Pidgin[^Pidgin]           |        |
| ONR    | vi/vim[^vi/vim]           |        |
| ONR    | mysql[^mysql]             |        |
| ONR    | Chromium[^Chromium]       |        |
| ONR    | Firefox[^Firefox]         |        |
| ONR    | Notepad++[^Notepad++]     |        |
| DARPA  | nginx[^nginx]             |        |
| DARPA  | lighttpd[^lighttpd]       |        |
| DARPA  | unrealircd[^unrealircd]   |        |
| DARPA  | anope[^anope]             |        |
| DARPA  | samba[^samba]             |        |
| DARPA  | ssh[^ssh]                 |        |
| DARPA  | memcached[^memcached]     |        |
| DARPA  | redis[^redis]             |        |
| DARPA  | squid[^squid]             |        |
| DARPA  | dnsmasq[^dnsmasq]         |        |
| DARPA  | bind[^bind]               |        |
| DARPA  | qmail[^qmail]             |        |
| DARPA  | sendmail[^sendmail]       |        |
| DARPA  | pks[^pks]                 |        |
| DARPA  | zeromq[^zeromq]           |        |
| DARPA  | asterisk[^asterisk]       |        |
| DARPA  | mosh[^mosh]               |        |
| DARPA  | filezilla[^filezilla]     |        |
| DARPA  | proftpd[^proftpd]         |        |
| DARPA  | sipwitch[^sipwitch]       |        |
| DARPA  | openvpn[^openvpn]         |        |
| DARPA  | leafnode[^leafnode]       |        |
| DARPA  | monerod[^monerod]         |        |
| DARPA  | bitcoind[^bitcoind]       |        |
| DARPA  | snort[^snort]             |        |

[^nginx]: https://nginx.org/en/
[^lighttpd]: https://www.lighttpd.net/
[^unrealircd]: https://www.unrealircd.org/
[^anope]: https://github.com/anope/anope
[^samba]: https://www.samba.org/
[^ssh]: https://www.openssh.com/
[^memcached]: https://github.com/memcached/memcached
[^redis]: https://redis.io/
[^squid]: http://www.squid-cache.org/
[^dnsmasq]: http://www.thekelleys.org.uk/dnsmasq/doc.html
[^bind]: https://www.isc.org/downloads/bind/
[^qmail]: http://cr.yp.to/qmail.html
[^sendmail]: https://www.proofpoint.com/us/open-source-email-solution
[^pks]: http://pks.sourceforge.net/
[^zeromq]: http://zeromq.org/
[^asterisk]: https://www.asterisk.org/
[^mosh]: https://mosh.org/
[^filezilla]: https://filezilla-project.org/ (FTP server)
[^proftpd]: http://www.proftpd.org/
[^sipwitch]: http://www.gnu.org/software/sipwitch/
[^openvpn]: https://openvpn.net/
[^leafnode]: http://leafnode.sourceforge.net/download.shtml
[^monerod]: https://getmonero.org/resources/user-guides/vps_run_node.html (monerod)
[^bitcoind]: https://en.bitcoin.it/wiki/Bitcoind
[^snort]: https://www.snort.org/
[^VLC]: https://github.com/videolan/vlc
[^Libreoffice]: https://github.com/LibreOffice/core
[^ssh]: https://github.com/openssh/openssh-portable
[^calculator]: https://github.com/microsoft/calculator
[^postfix]: http://mirror.jaleco.com/postfix-release/
[^zip]: http://infozip.sourceforge.net/Zip.html#Sources
[^PDF]: https://gitlab.gnome.org/GNOME/evince
[^Pidgin]: https://developer.pidgin.im/wiki/UsingPidginMercurial
[^vi/vim]: https://github.com/vim/vim
[^mysql]: https://github.com/mysql/mysql-server
[^Chromium]: https://chromium.googlesource.com/chromium/src/
[^Firefox]: https://firefox-source-docs.mozilla.org/contributing/contribution_quickref.html
[^Notepad++]: https://github.com/notepad-plus-plus/notepad-plus-plus


## Tools

| Tool           | Category                 |
|----------------|--------------------------|
| [Angr][]       | Analysis                 |
| [Ghidra][]     | Analysis                 |
| [ddisasm][]    | Rewrite through assembly |
| [Uroboros][]   | Rewrite through assembly |
| [Retrowrite][] | Rewrite through assembly |
| [multiverse][] | Rewrite through assembly |
| [McSema][]     | Rewrite through LLVM     |
| [mctoll][]     | Rewrite through LLVM     |
| [Zipr][]       | Rewrite direct to binary |
| [Egalito][]    | Rewrite direct to binary |

### Tool ISA/OS coverage

| Tool       | x86-64 Linux/ELF | x86-32 Linux/ELF | x86-64 Windows/PE | ARM64 Linux/Elf | ARM32 Linux/ELF | Mips64 Linux/Elf | Mips32 Linux/Elf | PPC64 Linux/Elf | PPC32 Linux/Elf |
|------------|------------------|------------------|-------------------|-----------------|-----------------|------------------|------------------|-----------------|-----------------|
| Angr       | ✓                | ✓                | ✓                 | ✘               | ✓               | ✓                | ✓                | ✓               | ✓               |
| Ghidra     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| DDisasm    | ✓                | ✓                | ✓                 | ✓               | ✓               | ✘                | ✓                | ✘               | ✘               |
| Uroboros   | ✓                | ✓                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| Retrowrite | ✓                | ✘                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| multiverse | ✓                | ✓                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| McSema     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| McToll     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| Zipr       | ✓                | ✓                | ✓                 | ✓               | ✓               | ✓                | ✓                | ✓               | ✓               |
| Egalito    | ✓                | ✘                | ✘                 | ✓               | ✘               | ✘                | ✘                | ✘               | ✘               |

[RetDec]: https://retdec.com
[mctoll]: https://github.com/microsoft/llvm-mctoll
[Radare2]: https://en.wikipedia.org/wiki/Radare2
[ddisasm]: https://github.com/grammatech/ddisasm
[Egalito]: https://egalito.org
[Retrowrite]: https://github.com/HexHive/retrowrite
[Ghidra]: https://ghidra.re
[Angr]: http://angr.io/
[Anvill]: https://github.com/lifting-bits/anvill
[BAP]: https://github.com/BinaryAnalysisPlatform/bap
[BinRec]: lifters/BinRec
[Binary Ninja]: https://binary.ninja/
[Bistro]: http://citeseerx.ist.psu.edu/viewdoc/download?doi=10.1.1.309.105&rep=rep1&type=pdf
[Diablo]: http://diablo.elis.ugent.be/
[EEL]: http://pages.cs.wisc.edu/~larus/eel.html
[Zipr]: https://git.zephyr-software.com/opensrc
[IRDB-examples]: https://git.zephyr-software.com/opensrc/irdb-cookbook-examples
[Macaw]: https://github.com/GaloisInc/macaw
[McSema]: https://github.com/trailofbits/mcsema
[mctoll]: https://github.com/microsoft/llvm-mctoll
[psi]: http://seclab.cs.stonybrook.edu/seclab/pubs/vee14.pdf
[Pharos]: https://github.com/cmu-sei/pharos
[Reins]: https://www.utdallas.edu/~zhiqiang.lin/file/ACSAC12.pdf
[Remill]: https://github.com/lifting-bits/remill
[SecondWrite]: https://www.researchgate.net/profile/Matthew_Smithson/publication/257028163_Static_Binary_Rewriting_without_Supplemental_Information_Overcoming_the_Tradeoff_between_Coverage_and_Correctness/links/00b4952439bc3c2d75000000.pdf
[Shuffler]: https://www.usenix.org/system/files/conference/osdi16/osdi16-williams-king.pdf
[Uroboros]: https://github.com/s3team/uroboros
[multiverse]: https://github.com/utds3lab/multiverse


# Experimental Results

## Subject Functionality

<!-- Ideall we fill this in with a script enabling easy re-runs. -->

```bash
for i in $(seq 2 9);do
    (
        echo $(head -1 results.txt|cut -f$i)
        echo $(cut -f$i results.txt|grep -c 0,)
        echo $(cut -f$i results.txt|grep -c ,0)
    )|tr '\n' ' '
    echo
done|sed 's/ / | /g;s/^/| /'
```

Table: Number of x64 Linux binaries out of 3344 total that rewrite successfully with both Null and AFL transforms.  Success in this context means a rewritten binary is created and passes a very trivial smoke test.  *Note these are early partial results and have not been confirmed.*

| Tool       | Null Transform | AFL Transform |
|------------|----------------|---------------|
| ddisasm    | 2861           | 2346          |
| egalito    | 983            | 0             |
| mctoll     | 30             | 30            |
| multiverse | 362            | 0             |
| reopt      | 1134           | 0             |
| retrowrite | 309            | 254           |
| uroboros   | 96             | 0             |
| zipr       | 2719           | 1592          |

## Subject Size

Change in size of binaries after rewriting.

```bash
for i in $(seq 2 9);do
  echo "$(head -1 sizes.txt|cut -f$i) $(cut -f$i sizes.txt|grep -v '∅'|sed '1d'|datamash mean 1)"
done|sed 's/ / | /;s/^/| /'
```

Table: Average percent size increase of rewritten binaries for each tool.

| Tool       | Rewritten subject size increase |
|------------|---------------------------------|
| ddisasm    | 91.054093935734                 |
| egalito    | 168.4548442204                  |
| mctoll     | 128.22219333333                 |
| multiverse | 871.76243897727                 |
| retrowrite | 80.657282335329                 |
| uroboros   | 148.97550361111                 |
| zipr       | 139.94680164694                 |


```bash
(
  echo -n "Tool "
  head -1 sizes.txt|cut -f2-
  for i in $(seq 2 8);do
    echo -n "$(head -1 sizes.txt|cut -f$i) "
    for j in $(seq 2 8);do
    if [ $i -eq $j ];then
      echo -n "100 "
    elif [ $i -lt $j ];then
      echo -n "$(cut -f$i,$j sizes.txt|grep -v ∅|awk '{left += $1; right += $2} END { print ((left / right) * 100)}' || echo "ERR") "
    else
      echo -n "$(cut -f$i,$j sizes.txt|grep -v ∅|awk '{right += $1; left += $2} END { print ((left / right) * 100)}' || echo "ERR") "
    fi
    done
  echo
  done 2>/dev/null
)|sed 's/[[:space:]]/ | /g;s/^/| /'
```

Table: Comparative size of rewritten binaries between rewriting tools.  In each cell, the ratio of the rewritten sizes of those benchmark binaries successfully rewritten by both tools are given as the row tool as a percent of the size of the column tool.  So, e.g., multiverse binaries are just over 9 times bigger than ddisasm rewritten binaries on average.

| Tool       | ddisasm | egalito | mctoll  | multiverse | retrowrite | uroboros | zipr    |
|------------|---------|---------|---------|------------|------------|----------|---------|
| ddisasm    | 100     | 51.2385 | 100.52  | 10.6692    | 109.954    | 64.5106  | 64.2107 |
| egalito    | 195.166 | 100     | 189.775 | 21.572     | 171.231    | 95.5773  | 123.073 |
| mctoll     | 99.4828 | 52.6941 | 100     | 27.0833    | 127.143    | 129.167  | 84.6041 |
| multiverse | 937.281 | 463.565 | 369.231 | 100        | 991.078    | 567.147  | 624.174 |
| retrowrite | 90.947  | 58.4006 | 78.6517 | 10.09      | 100        | ERR      | 65.6555 |
| uroboros   | 155.013 | 104.627 | 77.4194 | 17.6321    | ERR        | 100      | 109.412 |
| zipr       | 155.737 | 81.2525 | 118.198 | 16.0212    | 152.31     | 91.3976  | 100     |

## Subject Runtime

## Tool Runtime

```bash
for i in $(seq 2 8);do
  echo "$(head -1 perf.txt|cut -f$i) $(cut -f$i perf.txt|sed 's/|[^[:space:]]\+//g;s/|/∅/g'|sed '1d'|grep -v '∅'|datamash mean 1)"
done|sed 's/ / | /;s/^/| /'
```

Table: Average tool runtime in seconds for those binaries the tool was able to rewrite.

| Tool       | Runtime         |
|------------|-----------------|
| ddisasm    | 72.821486244019 |
| egalito    | 454.4009919089  |
| mctoll     | 31.779114832536 |
| multiverse | 1200.5930464217 |
| retrowrite | 172.48288008565 |
| uroboros   | 18.413276912661 |
| zipr       | 380.04771295989 |

```bash
(
  echo -n "Tool "
  head -1 perf.txt|cut -f2-
  for i in $(seq 2 8);do
    echo -n "$(head -1 perf.txt|cut -f$i) "
    for j in $(seq 2 8);do
    if [ $i -eq $j ];then
      echo -n "100 "
    elif [ $i -lt $j ];then
      echo -n "$(cut -f$i,$j perf.txt|sed 's/|[^[:space:]]\+//g;s/|/∅/g'|grep -v ∅|awk '{left += $1; right += $2} END { print ((left / right) * 100)}' || echo "ERR") "
    else
      echo -n "$(cut -f$i,$j perf.txt|sed 's/|[^[:space:]]\+//g;s/|/∅/g'|grep -v ∅|awk '{right += $1; left += $2} END { print ((left / right) * 100)}' || echo "ERR") "
    fi
    done
  echo
  done 2>/dev/null
)|sed 's/[[:space:]]/ | /g;s/^/| /'
```

Table: Comparative runtime in seconds between rewriting tools.  In each cell, the ratio of the rewritten sizes of those benchmark binaries successfully rewritten by both tools are given as the row tool as a percent of the size of the column tool.  So, e.g., uroboros runtime is roughly 14% of the runtime of ddisasm.

| Tool       | ddisasm | egalito | mctoll  | multiverse | retrowrite | uroboros | zipr    |
|------------|---------|---------|---------|------------|------------|----------|---------|
| ddisasm    | 100     | 15.9563 | 229.149 | 4.38611    | 18.0625    | 718.527  | 21.024  |
| egalito    | 626.712 | 100     | 1428.81 | 18.2241    | 341.708    | 2211.96  | 128.836 |
| mctoll     | 43.6398 | 6.99882 | 100     | 0.477249   | 0.744058   | 197.447  | 9.14992 |
| multiverse | 2279.92 | 548.723 | 20953.4 | 100        | 262.232    | 20416.7  | 862.979 |
| retrowrite | 553.633 | 29.2648 | 13439.8 | 38.1342    | 100        | 700      | 50.1544 |
| uroboros   | 13.9174 | 4.52088 | 50.6464 | 0.489796   | 14.2857    | 100      | 6.01503 |
| zipr       | 475.647 | 77.6182 | 1092.91 | 11.5878    | 199.384    | 1662.5   | 100     |

## Tool Memory High-water Mark

```bash
for i in $(seq 2 8);do
  echo "$(head -1 perf.txt|cut -f$i) $(cut -f$i perf.txt|sed 's/[^[:space:]]\+|//g;s/|/∅/g'|sed '1d'|grep -v '∅'|datamash mean 1)"
done|sed 's/ / | /;s/^/| /'
```

Table: Average tool memory high-water mark in kilobytes for those binaries the tool was able to rewrite.

| Tool       | Memory high-water mark |
|------------|------------------------|
| ddisasm    | 509216.18660287        |
| egalito    | 10433233.077615        |
| mctoll     | 559635.80980861        |
| multiverse | 694832.33268859        |
| retrowrite | 2496095.8115632        |
| uroboros   | 93414.199052133        |
| zipr       | 1305405.4888963        |

```bash
(
  echo -n "Tool "
  head -1 perf.txt|cut -f2-
  for i in $(seq 2 8);do
    echo -n "$(head -1 perf.txt|cut -f$i) "
    for j in $(seq 2 8);do
    if [ $i -eq $j ];then
      echo -n "100 "
    elif [ $i -lt $j ];then
      echo -n "$(cut -f$i,$j perf.txt|sed 's/[^[:space:]]\+|//g;s/|/∅/g'|grep -v ∅|awk '{left += $1; right += $2} END { print ((left / right) * 100)}' || echo "ERR") "
    else
      echo -n "$(cut -f$i,$j perf.txt|sed 's/[^[:space:]]\+|//g;s/|/∅/g'|grep -v ∅|awk '{right += $1; left += $2} END { print ((left / right) * 100)}' || echo "ERR") "
    fi
    done
  echo
  done 2>/dev/null
)|sed 's/[[:space:]]/ | /g;s/^/| /'
```

Table: Comparative memory high-water mark in kilobytes between rewriting tools.  In each cell, the ratio of the rewritten sizes of those benchmark binaries successfully rewritten by both tools are given as the row tool as a percent of the size of the column tool.  So, e.g., uroboros runtime is roughly 14% of the runtime of ddisasm.

| Tool       | ddisasm | egalito  | mctoll  | multiverse | retrowrite | uroboros | zipr    |
|------------|---------|----------|---------|------------|------------|----------|---------|
| ddisasm    | 100     | 4.68824  | 90.9906 | 76.0823    | 18.7346    | 661.775  | 42.4768 |
| egalito    | 2133    | 100      | 1904.76 | 1431.44    | 395.814    | 11531.4  | 828.157 |
| mctoll     | 109.901 | 5.25001  | 100     | 66.2679    | 22.5698    | 641.455  | 43.6949 |
| multiverse | 131.437 | 6.98596  | 150.903 | 100        | 27.6871    | 822.168  | 104.693 |
| retrowrite | 533.771 | 25.2644  | 443.069 | 361.179    | 100        | 353.801  | 200.386 |
| uroboros   | 15.1109 | 0.867196 | 15.5895 | 12.163     | 28.2645    | 100      | 8.16464 |
| zipr       | 235.423 | 12.075   | 228.86  | 95.517     | 49.9037    | 1224.79  | 100     |

# Conclusion

> TODO: Scenarios in which different tools are appropriate.

> TODO: Suggestions for areas of future research.

# Acknowledgment

This material is based upon work supported by the Office of Naval
Research (ONR) under Contract No. N00014-21-C-1032.  Any opinions,
findings and conclusions or recommendations expressed in this material
are those of the author(s) and do not necessarily reflect the views of
the ONR.

# References
