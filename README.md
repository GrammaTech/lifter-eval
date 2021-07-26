Binary Analysis and Rewriting Tool Evaluation
=============================================

- [Experimental Methodology](#experimental-methodology)
- [Tools](#tools)
- [Subjects](#subjects)

> Start with a couple from each category to get the infrastructure in
> place.  Then expand from there

Related external publications and resources:
- [Mcsema: comparison with other machine code to llvm bitcode lifters](https://github.com/lifting-bits/mcsema#comparison-with-other-machine-code-to-llvm-bitcode-lifters)
- [SoK: All You Ever Wanted to Know About x86/x64 Binary Disassembly But Were Afraid to Ask](https://arxiv.org/abs/2007.14266)
- [On the Generation of Disassembly Ground Truth and the Evaluation of Disassemblers](https://dl.acm.org/doi/10.1145/3411502.3418429) <- *We should probably use this.*
  - [https://github.com/pangine](https://github.com/pangine)
  - [https://github.com/pangine/disasm-benchmark](https://github.com/pangine/disasm-benchmark)
- Scalable Validation of Binary Lifters

# Experimental Methodology

1. For every member of the [Subjects](#subjects) corpus:

2. Compile on an x64 Linux machine with each of
   [Compilers](#compilers) using each of [Flags](flags).  All programs
   compiled as position dependent code.

3. Lift each binary to LLVM/ASM with every member of the
   [Tools](#tools) corpus.  This will result in an LLVM/ASM corpus.

    > Do we want to measure performance of the lifters themselves?
    > E.g., their runtime and memory consumption.

4. The [ASM-lift](#asm-lift) tools will product `project-#-#` files
   for each binary while the [ASM-rewrite](#asm-rewrite) and
   [LLVM-rewrite](#llvm-rewrite) tools will produce `ir-#-#`. For
   every `project-#-#` and `ir-#-#` perform a `lifting-eval`.  This will
   measure:
   - symbolization
   - code vs. data
   - (function boundary?)

5. For the *LLVM* IR review the applicability of
   [llvm-passes](llvm-passes) over the IR.  Some of these passes may
   result in new modified LLVM IR instances to be added to the IR
   corpus.

6. For the *ASM* IR, we will review the transformability of the
   subsequent IR by applying AFL++'s ASM instrumentation pass to the
   resulting ASM.  The modified ASM will be added to the IR corpus.

7. Re-assemble and link every IR in the corpus to a new binary.

    1. Reassemble and re-link the IR to a new binary.

    3. Evaluate the following properties of the new binary as compared to the original.

        - **filesize** as measured using [Bloaty][].
        - **runtime** as measured running over the binary's test suite
          using the `/usr/bin/time` command on a quiescent system.
        - **memory highwater mark** as measured running over the
          binary's test suite using the `/usr/bin/time` command on a
          quiescent system.
        - **functionality** measured as functional equivalence
          (identical passes and failures) against the binary's test
          suite.

[Bloaty]: https://github.com/google/bloaty

```mermaid
graph LR

  source
  compile

  binary-1
  binary-2
  binary-n

  tool-1
  tool-2
  tool-n

  project-1-1
  project-1-2
  project-1-n
  ir-2-1
  ir-2-2
  ir-2-n
  ir-n-1
  ir-n-2
  ir-n-n

  source --> compile

  compile --> binary-1
  compile --> binary-2
  compile --> binary-n

  binary-1 --> tool-1
  binary-2 --> tool-1
  binary-n --> tool-1

  binary-1 --> tool-2
  binary-2 --> tool-2
  binary-n --> tool-2

  binary-1 --> tool-n
  binary-2 --> tool-n
  binary-n --> tool-n

  tool-1 --> project-1-1
  tool-1 --> project-1-2
  tool-1 --> project-1-n

  tool-2 --> ir-2-1
  tool-2 --> ir-2-2
  tool-2 --> ir-2-n

  tool-n --> ir-n-1
  tool-n --> ir-n-2
  tool-n --> ir-n-n

  project-1-1 --> lifting-eval
  project-1-2 --> lifting-eval
  project-1-n --> lifting-eval
  ir-2-1 --> lifting-eval
  ir-2-2 --> lifting-eval
  ir-2-n --> lifting-eval
  ir-n-1 --> lifting-eval
  ir-n-2 --> lifting-eval
  ir-n-n --> lifting-eval

  lifting-eval --> lifting-results

  ir-2-1 --> rewrite
  ir-2-2 --> rewrite
  ir-2-n --> rewrite
  ir-n-1 --> rewrite
  ir-n-2 --> rewrite
  ir-n-n --> rewrite

  rewrite --> bin-1-1
  rewrite --> bin-1-2
  rewrite --> bin-1-n
  rewrite --> bin-2-1
  rewrite --> bin-2-2
  rewrite --> bin-2-n
  rewrite --> bin-n-1
  rewrite --> bin-n-2
  rewrite --> bin-n-n

  bin-1-1 --> rewriting-eval
  bin-1-2 --> rewriting-eval
  bin-1-n --> rewriting-eval
  bin-2-1 --> rewriting-eval
  bin-2-2 --> rewriting-eval
  bin-2-n --> rewriting-eval
  bin-n-1 --> rewriting-eval
  bin-n-2 --> rewriting-eval
  bin-n-n --> rewriting-eval

  rewriting-eval --> rewriting-results

```

## Definition of the above

source
:   Source for the target binaries.

compile
:   Compile with multiple compilers and flags.

binary-1..n
:   Resulting compiled binaries

tool-1..n
:   Binary analysis and rewriting tools.


# Tools

> As available!  Plug in as we get them.


## ASM-lift
- [Angr][]
- [BAP][]
- [Ghidra][]
- [Radare2][]
- [Pharos][]


## ASM-rewrite
- [ddisasm][]
- [Zipr/Zafl][] and [IRDB-examples][]
- [Uroboros][] -- https://github.com/s3team/uroboros/issues/2#issuecomment-883575685 (notified via emailed 2021-07-20)
- [Egalito][] -- https://github.com/columbia/egalito/issues/31#issuecomment-881975035 (notified via personal communication 2021-07-20)
- [Retrowrite][]
- [multiverse][] -- https://github.com/utds3lab/multiverse/issues/10 (notified via emailed 2021-07-20)


## LLVM-rewrite
- [BinRec][]
- [Macaw][]
- [McSema][] / [Anvill][] / [Remill][]
- [llvm-mctoll][]
- [RetDec][]

## Tool ISA/OS coverage

| Tool       | x86-64 Linux/ELF | x86-32 Linux/ELF | x86-64 Windows/PE | ARM64 Linux/Elf | ARM32 Linux/ELF | Mips64 Linux/Elf | Mips32 Linux/Elf | PPC64 Linux/Elf | PPC32 Linux/Elf |
|------------|------------------|------------------|-------------------|-----------------|-----------------|------------------|------------------|-----------------|-----------------|
| DDisasm    | ✓                | ✓                | ✓                 | ✓               | ✓               | ✘                | ✓                | ✘               | ✘               |
| Zipr       | ✓                | ✓                | ✓                 | ✓               | ✓               | ✓                | ✓                | ✓               | ✓               |
| Uroboros   | ✓                | ✓                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| Egalito    | ✓                | ✘                | ✘                 | ✓               | ✘               | ✘                | ✘                | ✘               | ✘               |
| Retrowrite | ✓                | ✘                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| multiverse | ✓                | ✓                | ✘                 | ✘               | ✘               | ✘                | ✘                | ✘               | ✘               |
| BinRec     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| Macaw      | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| McSema     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| McToll     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| RetDec     | ✓                | ✓                | ✓                 | ✘               | ✓               | ✘                | ✓                | ✘               | ✓               |
| Angr       | ✓                | ✓                | ✓                 | ✘               | ✓               | ✓                | ✓                | ✓               | ✓               |
| BAP        | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| Ghidra     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| Radare2    | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |
| Pharos     | ✓                |                  |                   |                 |                 |                  |                  |                 |                 |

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


# Subjects

> As available!  Plug in as we get them.

## ONR programs
> These are the "official" subject programs.

- [ ] VLC media player -- https://github.com/videolan/vlc
- [ ] Libreoffice -- https://github.com/LibreOffice/core
- [ ] ssh -- https://github.com/openssh/openssh-portable
- [ ] calculator -- https://github.com/microsoft/calculator
- [ ] postfix -- http://mirror.jaleco.com/postfix-release/
- [ ] zip -- http://infozip.sourceforge.net/Zip.html#Sources
- [ ] PDF (Evince) -- https://gitlab.gnome.org/GNOME/evince
- [ ] Pidgin -- https://developer.pidgin.im/wiki/UsingPidginMercurial
- [ ] vi/vim -- https://github.com/vim/vim
- [ ] type -- This command is built into the shell on Windows. Should we do something else?
- [ ] cat -- This is actually part of coreutils.  Do we want to run coreutils?
- [ ] mysql -- https://github.com/mysql/mysql-server
- [ ] Chromium -- https://chromium.googlesource.com/chromium/src/
- [ ] Firefox -- https://firefox-source-docs.mozilla.org/contributing/contribution_quickref.html
- [ ] Notepad++ -- https://github.com/notepad-plus-plus/notepad-plus-plus

## CFAR programs (original list from CFAR PM Jacob Torrey)

- https://nginx.org/en/
- https://www.lighttpd.net/
- https://www.unrealircd.org/
- https://github.com/anope/anope
- https://www.samba.org/ (Samba daemon)
- https://www.openssh.com/ (sshd)
- https://github.com/memcached/memcached
- https://redis.io/
- http://www.squid-cache.org/
- http://www.thekelleys.org.uk/dnsmasq/doc.html
- https://www.isc.org/downloads/bind/
- http://cr.yp.to/qmail.html
- https://www.proofpoint.com/us/open-source-email-solution (sendmail)
- http://pks.sourceforge.net/
- http://zeromq.org/
- https://www.asterisk.org/
- https://mosh.org/
- https://filezilla-project.org/ (FTP server)
- http://www.proftpd.org/
- http://www.gnu.org/software/sipwitch/
- https://openvpn.net/
- http://leafnode.sourceforge.net/download.shtml
- https://getmonero.org/resources/user-guides/vps_run_node.html (monerod)
- https://en.bitcoin.it/wiki/Bitcoind
- https://www.snort.org/

## Thoughts
- SQLite
- lighttpd
- nginx
- VI
- Emacs
- ffmpeg
- imagemagick
- MySQL
- OpenVPN
- PHP
- Firefox
- Parsec
- Top N apt-get packages with source packages. -- Try to find test suites for them.
- Many Bugs and BugZoo

## Control points for subjects

compile with flags
:   take flags and build

binaries
:   paths to the built binaries

test
:   run the test and get back (single Boolean)
    with binaries replaced in place in the project directory


# Compilers and Compilation Flags

## Compilers
- gcc
- clang
- icx

Try to get one old version and one new for each compiler.

## Flags
- Symbols and Relocations
- Stripped
- -O0, -O1, -O2, -O3 -Os, -Ofast, -Fpie, -Fno-pie, -static


# OSs
- Linux / ELF
- Windows / PE


# ISA
- Intel x64
- ARM64


# Stripped
- stripped of symbols and relocations
- not stripped
