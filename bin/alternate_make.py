#!/usr/bin/env python3
import argparse
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from functools import partial
import itertools
import os
import re
import shlex
import subprocess
import tempfile
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Type, Union

from parallelize import (
    Mutex,
    ProcessScheduler,
    Task,
    TaskState,
    print_cmd,
    run_tasks,
    serial_tasks_from_commands,
)


class ISA(Enum):
    x64 = "x86_64"
    x86 = "x86"
    arm64 = "aarch64"
    arm = "arm"


class OS(Enum):
    ubuntu16 = "ubuntu16"
    ubuntu20 = "ubuntu20"


class Pie(Enum):
    pie = "pie"
    nopie = "nopie"


class Compiler(Enum):
    gcc = "gcc"
    clang = "clang"
    icx = "icx"


class Optimization(Enum):
    _0 = "O0"
    _1 = "O1"
    _2 = "O2"
    _3 = "O3"
    s = "Os"
    fast = "Ofast"


class LLVMObfuscation(Enum):
    fla = "fla"
    sub = "sub"
    bcf = "bcf"


class Strip(Enum):
    strip = "strip"
    nostrip = "nostrip"


@dataclass
class Target:
    isa: ISA
    os: OS
    subject: str
    compiler: Compiler
    pie: Pie
    flags: Union[Optimization, LLVMObfuscation]
    strip: Strip


def add_options_no_target(parser):
    parser.add_argument("--isa", nargs="+", default=[], help=enum_help(ISA), type=ISA)
    parser.add_argument("--os", nargs="+", default=[], help=enum_help(OS), type=OS)
    parser.add_argument(
        "--subject",
        nargs="+",
        default=all_subjects(),
        help="subject(s), all by default: %(default)s",
    )
    parser.add_argument(
        "--compiler", nargs="+", help=enum_help(Compiler), type=Compiler
    )
    parser.add_argument(
        "--optimize",
        nargs="+",
        default=[],
        help=enum_help(Optimization),
        type=Optimization,
    )
    parser.add_argument(
        "--obfuscate",
        nargs="+",
        default=[],
        help=enum_help(LLVMObfuscation),
        type=LLVMObfuscation,
    )
    parser.add_argument("--pie", nargs="+", help=enum_help(Pie), type=Pie)
    parser.add_argument("--strip", nargs="+", help=enum_help(Strip), type=Strip)


def add_target_options(parser):
    add_options_no_target(parser)
    parser.add_argument("target_ext", nargs="+", type=str, help="target extension(s)")


def _parse_args():
    parser = argparse.ArgumentParser(description="Run make")
    parser.add_argument(
        "--sandbox-volume",
        action="store_true",
        help="use a separate docker volume as a sandbox for each ISA/OS"
        f" ('{_sandbox_volume(ISA.x64, OS.ubuntu20)}')"
        " otherwise use the current directory",
    )
    parser.add_argument(
        "--results-volume", help="use a separate docker volume for the results"
    )
    parser.add_argument(
        "--max-containers",
        type=int,
        metavar="N",
        default=1,
        help="run up to N docker containers in parallel, " "default: %(default)s",
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        default=False,
        help="build multiple binaries within the same" " docker container",
    )
    parser.add_argument(
        "--ignore-batch-errors",
        action="store_true",
        default=False,
        help="keep going even if a particular target in --batch fails",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="only print what is going to be run",
    )
    parser.add_argument(
        "--always-make",
        action="store_true",
        default=False,
        help="tell make to disregard timestamps and make the specified target",
    )
    parser.add_argument(
        "--single-target",
        action="store_true",
        default=False,
        help="make only one target per subject in a sandbox (useful for initializing sandbox volumes)",
    )
    parser.add_argument(
        "--image",
        help="use this custom docker image for all actions",
    )
    add_target_options(parser)

    result = parser.parse_args()
    if result.ignore_batch_errors and not result.batch:
        parser.error('"--ignore-batch-errors" can be used only with "--batch".')
    return result


def main():
    opts = _parse_args()
    spec = CollectionSpec(
        opts.isa,
        opts.os,
        opts.compiler,
        opts.pie,
        opts.optimize,
        opts.obfuscate,
        opts.strip,
    )
    targets, skipped = collect_targets(opts.subject, spec)
    if opts.single_target:
        targets = _single_subject_target_per_sandbox(
            targets, opts.sandbox_volume, skipped
        )

    if opts.sandbox_volume:
        _prepare_sandbox_volumes(targets, opts)
    env_targets = group_targets_by_env(
        targets,
        opts.target_ext,
        opts.sandbox_volume,
        opts.results_volume,
        opts.batch,
        opts.image,
    )
    results = Results(opts.dry_run)
    tasks = _make_tasks(
        env_targets, opts.ignore_batch_errors, opts.always_make, results
    )
    _run_tasks(tasks, opts)
    dump_stat(results.ok, skipped, results.failed)


repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def all_subjects():
    result = []
    for f in os.listdir(os.path.join(repo_root, "subjects")):
        name, ext = os.path.splitext(f)
        if ext == ".sh":
            result.append(name)
    result.sort()
    return result


class CollectionSpec:
    def __init__(
        self,
        isas: List[ISA] = None,
        os_list: List[OS] = None,
        compilers: List[Compiler] = None,
        pie_options: List[Pie] = None,
        optimizations: List[Optimization] = None,
        obfuscations: List[LLVMObfuscation] = None,
        strip_options: List[Strip] = None,
    ):
        self.isas = isas or list(ISA)
        self.os_list = os_list or list(OS)
        self.compilers = compilers or list(Compiler)
        self.pie_options = pie_options or list(Pie)
        self.optimizations = optimizations or (
            [] if obfuscations else list(Optimization)
        )
        self.obfuscations = obfuscations or (
            [] if optimizations else list(LLVMObfuscation)
        )
        self.strip_options = strip_options or list(Strip)


def collect_targets(
    subjects: List[str], spec: CollectionSpec = None
) -> Tuple[List[Target], List[Target]]:
    targets: List[Target] = []
    skipped: List[Target] = []
    spec = spec or CollectionSpec()
    for args in itertools.product(
        spec.isas,
        spec.os_list,
        subjects,
        spec.compilers,
        spec.pie_options,
        itertools.chain(spec.optimizations, spec.obfuscations),
        spec.strip_options,
    ):
        t = Target(*args)
        if (
            t.isa == ISA.x64 or (t.os == OS.ubuntu20 and t.compiler != Compiler.icx)
        ) and (
            t.flags not in LLVMObfuscation
            or (
                t.compiler == Compiler.clang
                and t.os == OS.ubuntu20
                and t.isa == ISA.x64
            )
        ):
            if should_be_skipped(t):
                res = skipped
            else:
                res = targets
            res.append(t)

    return targets, skipped


def enum_help(e: Type[Enum]):
    return "{%s}" % ",".join(v.value for v in e)


class TargetEnv:
    root_dir = "/lifter-eval"
    results_subdir = "results"

    def __init__(
        self,
        image: str,
        build_volume: Optional[str] = None,
        results_volume: Optional[str] = None,
    ):
        self.__build_volume = build_volume
        self.__results_volume = results_volume
        self.__image = image

    def build_volume(self):
        return self.__build_volume

    def results_dir(self):
        return f"{self.root_dir}/{self.results_subdir}"

    def make_cmd(self, cmd, env=None, hostname=None):
        return self.__docker_run_cmd(cmd, env, hostname)

    def __docker_run_cmd(self, cmd, env=None, hostname=None):
        if self.__image.endswith(_icx_image_suffix):
            cmd = as_bash_args(
                [". /opt/intel/oneapi/setvars.sh", " ".join(map(shlex.quote, cmd))]
            )

        result = ["docker", "run", "--rm", "-w", self.root_dir]
        if env:
            result.extend(
                itertools.chain(*(["-e", f"{k}={v}"] for k, v in env.items()))
            )
        if hostname:
            result += ["--hostname", hostname]

        volumes = {self.__build_volume or os.getcwd(): self.root_dir}
        if self.__results_volume is None and self.__build_volume:
            results_volume = f"{os.getcwd()}/{self.results_subdir}"
        else:
            results_volume = self.__results_volume
        if results_volume:
            results_dir = self.results_dir()
            volumes[results_volume] = results_dir
        result.extend(
            itertools.chain(*(["-v", f"{k}:{v}"] for k, v in volumes.items()))
        )

        result += [self.__image] + cmd
        return result


def _sandbox_volume(isa: ISA, os: OS):
    return f"sandbox.{isa.value}.{os.value}"


MakeTargetT = Tuple[Target, str]


def _single_subject_target_per_sandbox(
    targets: Sequence[Target], sandbox_volume: bool, skipped: List[Target]
) -> List[Target]:
    result = []
    unique = set()
    for t in targets:
        key = (_sandbox_volume(t.isa, t.os), t.subject) if sandbox_volume else t.subject
        if key in unique:
            skipped.append(t)
        else:
            unique.add(key)
            result.append(t)
    return result


def _prepare_sandbox_volumes(targets: Sequence[Target], opts):
    unique_isa_os = set([(t.isa, t.os) for t in targets])
    tasks = list(
        itertools.chain(*[_prepare_volume(*isa_os, opts.image) for isa_os in unique_isa_os])
    )
    _run_tasks(tasks, opts)
    if any(t.state() == TaskState.FAILED for t in tasks):
        raise Exception("there were errors while preparing sandbox volumes")


def _run_tasks(tasks: Sequence[Task], opts):
    if opts.dry_run:
        for t in tasks:
            t.dry_run()
    else:
        run_tasks(tasks, ProcessScheduler(opts.max_containers))


def _subject_git_submodules(subject: str):
    special_cases = {
        "nginx": ["nginx", "nginx-tests"],
        "poppler": ["poppler", "poppler_test"],
    }
    return special_cases.get(subject, [subject])


def group_targets_by_env(
    targets: Sequence[Target],
    target_ext: List[str],
    sandbox_volume: bool = False,
    results_volume: Optional[str] = None,
    batch: bool = False,
    image: Optional[str] = None
) -> Iterable[Tuple[TargetEnv, List[MakeTargetT]]]:
    """Group targets by docker image and (maybe) sandbox volume so they
    could be made with one `make` call
    """
    if not batch:
        return (
            (
                TargetEnv(
                    image or _image(*_target_image_traits(t, ext)),
                    _sandbox_volume(t.isa, t.os) if sandbox_volume else None,
                    results_volume,
                ),
                [(t, ext)],
            )
            for ext in target_ext
            for t in targets
        )

    if image:
        targets_by_image = [(image, itertools.product(targets, target_ext))]
    else:
        targets_by_image = _group_targets_by_image(targets, target_ext)
    if not sandbox_volume:
        return (
            (TargetEnv(image, None, results_volume), targets)
            for image, targets in targets_by_image
        )

    result: List[Tuple[TargetEnv, List[MakeTargetT]]] = []
    for image, make_targets in targets_by_image:
        target_volumes = defaultdict(list)
        for t, ext in make_targets:
            target_volumes[_sandbox_volume(t.isa, t.os)].append((t, ext))
        result.extend(
            (TargetEnv(image, sandbox_volume_name, results_volume), targets)
            for sandbox_volume_name, targets in target_volumes.items()
        )
    return result


class Results:
    def __init__(self, dry_run: bool):
        self.__dry_run = dry_run
        self.ok: List[MakeTargetT] = []
        self.failed: List[MakeTargetT] = []

    def handle_make_result(
        self, make_targets: Iterable[MakeTargetT], env: TargetEnv, exit_code: int
    ):
        try:
            if exit_code:
                raise Exception(f"make's error code: {exit_code}")

            for t, ext in make_targets:
                if is_binary_target(ext):
                    _check_pie_and_isa(t, env, self.__dry_run)
        except Exception as x:
            self.failed.extend(make_targets)
            print(f"failed: {x}")
        else:
            self.ok.extend(make_targets)
            print("OK!")


def _make_tasks(
    env_targets: Iterable[Tuple[TargetEnv, List[MakeTargetT]]],
    ignore_batch_errors: bool,
    always_make: bool,
    results: Results,
) -> Iterable[Task]:
    # Tasks that can be run in parallel with other tasks
    result: List[Task] = []

    # Group targets by a subject - the same subject targets (.elf)
    # cannot be built in parallel with different options in the same sandbox
    exclusive_groups: Dict[str, Mutex] = defaultdict(Mutex)

    for env, grouped_targets in env_targets:
        # split .elf/.func targets and group them by subject/sandbox
        exclusive_targets: Dict[str, List[MakeTargetT]] = defaultdict(list)
        other_targets: List[MakeTargetT] = []
        for target, ext in grouped_targets:
            if is_target_exclusive_for_subject_sandbox(ext):
                group = exclusive_targets[_exclusive_target_tag(target, env)]
            else:
                group = other_targets
            group.append((target, ext))

        def make_task(
            make_targets: Iterable[MakeTargetT], mutex: Optional[Mutex] = None
        ):
            cmd = _make_cmd(make_targets, env, ignore_batch_errors, always_make)
            return Task(
                cmd,
                partial(results.handle_make_result, make_targets, env),
                mutex=mutex,
            )

        if other_targets:
            result.append(make_task(other_targets))
        for tag, subject_targets in exclusive_targets.items():
            mutex = exclusive_groups[tag]
            result.append(make_task(subject_targets, mutex))

    return result


def _exclusive_target_tag(t: Target, env: TargetEnv):
    result = t.subject
    bv = env.build_volume()
    if bv:
        result += f".{bv}"
    return result


def _group_targets_by_image(targets, exts) -> Iterable[Tuple[str, List[MakeTargetT]]]:
    group_by_image = defaultdict(list)
    for t in targets:
        for ext in exts:
            image = _image(*_target_image_traits(t, ext))
            group_by_image[image].append((t, ext))

    return group_by_image.items()


def _format_grouped_targets(grouped_targets):
    return "\n".join([binary_base(t) + ext for t, ext in grouped_targets])


def dump_stat(ok, skipped, failed):
    if ok:
        print("successful targets:\n" + _format_grouped_targets(ok))
    if skipped:
        print("skipped subjects:\n" + "\n".join(map(binary_base, skipped)))
    if failed:
        print("failed targets:\n" + _format_grouped_targets(failed))
    else:
        print("All subjects are OK!")


def binary_base(t: Target):
    compiler = "ollvm" if t.flags in LLVMObfuscation else t.compiler.value
    return (
        f"{t.isa.value}.{t.os.value}"
        f".{t.subject}.{compiler}.{t.flags.value}.{t.pie.value}"
        f".{t.strip.value}"
    )


BINARY_EXT = ".elf"


def binary_name(t: Target):
    return binary_base(t) + BINARY_EXT


def is_binary_target(ext: str):
    return ext == BINARY_EXT


def is_target_exclusive_for_subject_sandbox(ext: str):
    return is_binary_target(ext) or ext.endswith(".func")


SO_SUBJECTS = [
    "libreoffice",
    "libzmq",
    "poppler",
]

# These subjects require a prebuilt sandbox for evaluation
SANDBOX_SUBJECTS = [
    "lighttpd",
    "nginx",
    "redis",  # functional tests
] + SO_SUBJECTS


def should_be_skipped(t: Target):
    if t.os == OS.ubuntu16:
        if t.subject in [
            "asterisk",  # requires libjansson >= 2.11.
            "bitcoin",  # requires C++17 support
            "filezilla",  # requires C++17 support
            "gnome-calculator",  # new dependencies required (gee-0.8 found: NO found 0.18.0 but need: '>= 0.20.0')
            "libreoffice",  # gcc/clang too old
            "poppler",  # gcc/clang compile errors
            "samba",  # python version >= 3.6.0 required
            "sipwitch",  # gcc/clang compile errors
            "unrealircd",  # libargon2 required
            "vlc",  # gettext-0.19.8 or newer is required
        ]:
            return True

        if t.compiler == Compiler.icx:
            return True

        if t.compiler == Compiler.clang:
            if t.subject in ["mysql"]:
                # compilation error
                return True
            if t.subject == "monero" and t.flags != Optimization._0:
                # linking error
                return True

    elif t.isa == ISA.arm:
        if t.subject in [
            "bind",
            "libreoffice",  # building fails: "workdir/UnpackedTarball/jfreereport_libloader/common_build.xml:1072: Compile failed"
        ]:  # "./gen -s . -t" fails
            return True
        if t.compiler == Compiler.clang:
            if t.subject == "monero":
                # tests/unit_tests/node_server.cpp:408:55: error: non-constant-expression cannot be narrowed from type 'unsigned long long' to 'size_t' (aka 'unsigned int') in initializer list [-Wc++11-narrowing]
                return True
    elif t.isa == ISA.arm64:
        if t.subject in [
            "snort3",  # "libdnet": cannot guess build type
            "filezilla",  # builds but cannot run: "Unable to initialize GTK+"
            "libreoffice",  # builds but cannot run: "terminate called after throwing an instance of 'com::sun::star::uno::DeploymentException'"
        ]:
            return True
        if t.subject == "libzmq" and (
            t.compiler != Compiler.gcc or t.flags != Optimization._1
        ):
            return True  # testsuite fails

    elif t.isa == ISA.x86:
        if t.subject in [
            "gnome-calculator",  # Lib-gee rquires a number of dependecies
            "monero",  # cmake issues
            "poppler",  # cmake issues
            "libreoffice",  # jawt library
            "sipwitch",
        ]:
            return True
        if t.compiler == Compiler.clang:
            if t.subject in [
                "redis",  # link errors: deps/hdr_histogram/hdr_histogram.c:73: undefined reference to `__atomic_fetch_add_8' and others
            ]:
                return True

        if t.subject == "vlc":
            # video_filter/deinterlace/yadif_template.h:134:9: error: 'asm' operand has impossible constraints
            if t.compiler == Compiler.clang and t.flags == Optimization._0:
                return True
            if t.compiler == Compiler.gcc and t.flags in [
                Optimization._0,
                Optimization.s,
            ]:
                return True
    if t.pie != Pie.pie:
        if t.subject in SO_SUBJECTS + [
            "gnome-calculator",
            "lighttpd",
            "memcached",
            "redis",
        ]:
            return True

    if t.compiler == Compiler.gcc:
        if t.flags == Optimization._1 and t.subject == "libreoffice":
            # linking error
            return True
        if t.flags == Optimization._2 and t.subject == "hello":
            # the same as O3
            return True
        if t.flags == Optimization.fast and t.subject == "qmail":
            # the same as O3
            return True

    if t.compiler == Compiler.clang:
        if t.isa == ISA.x86:
            if t.subject in ["asterisk"]:
                # "libBlocksRuntime" is not available (no "libblocksruntime-dev:i386" package)
                return True
        if t.subject in [
            "bind",  # clang compiler error
            "gnome-calculator",  # gcc only supported
        ]:
            return True
        if t.subject == "hello":
            if t.flags in [Optimization._1, Optimization._2] or (
                t.flags == Optimization.s and t.pie == Pie.pie and t.os == OS.ubuntu16
            ):
                # the same as O3
                return True
            if t.flags == LLVMObfuscation.sub:
                # the same as LLVMObfuscation.fla
                return True
        if t.subject == "qmail" and t.flags == Optimization.fast:
            # the same as O3
            return True

        if t.subject == "vlc" and t.flags == Optimization._3:
            # the same as O2
            return True

        if t.flags in LLVMObfuscation:
            if t.subject in [
                "asterisk",  # "configure" error in "third-party/pjproject/source"
                "bitcoin",  # requires C++17 support
                "filezilla",  # requires C++17 support
                "libreoffice",  # must be at least Clang 5.0.2
                "memcached",  # "libclang_rt.profile-x86_64.a" missed + "-Wno-unused-command-line-argument" needed
                "monero",  # the -fla option: may only occur zero or one times
                "poppler",  # clang compile errors
                "snort3",  # "cannot find libdnet.so.1"
            ]:
                return True

            if t.subject == "samba" and t.pie == Pie.nopie:
                # unknown argument: '-no-pie'
                return True

            if t.flags == LLVMObfuscation.bcf and t.subject in [
                "anope",  # hangs on compiling "anope/include/version.cpp"
                "libzmq",  # hangs on compiling "src/address.cpp"
                "mosh",  # "configure" hangs on "checking whether std::shared_ptr is available..."
                "mysql",  # "configure" hangs on "Performing Test protobuf_HAVE_BUILTIN_ATOMICS"
                "sipwitch",  # hangs on compiling "service.cpp"
                "snort3",  # hangs on compiling "fst/daq_fst.cc"
                "squid",  # "configure" hangs on "checking whether linking without -latomic works..."
                "vlc",  # hangs
            ]:
                return True

    if t.compiler == Compiler.icx:
        if t.subject in [
            "mysql",  # error __FAST_MATH__ defined, refusing to compile
            "libreoffice",  # compilation error
            "gnome-calculator",  # gcc only supported
        ]:
            return True

        if t.subject == "hello" and t.flags in [Optimization._1, Optimization._2]:
            # the same as O3
            return True

        if t.subject == "vlc" and t.flags == Optimization._3:
            # the same as O2
            return True

        if t.flags not in [Optimization._0, Optimization._1]:
            if t.subject in ["bitcoin"]:
                # link errors
                return True

        if t.flags == Optimization.fast and t.subject in [
            "dnsmasq",
            "nginx",
            "qmail",
            "openssh",
            "pks",
            "sendmail",
            "zip",
        ]:
            # the same as O3
            return True

    if t.flags == Optimization.fast and t.subject in [
        "gnome-calculator",  # not supported
        "mysql",  # extra/duktape/duktape-2.6.0/src/duk_config.h:2893:2: error: #error __FAST_MATH__ defined, refusing to compile
    ]:
        return True

    return False


def _make_cmd(
    make_targets: Iterable[MakeTargetT],
    env: TargetEnv,
    ignore_batch_errors: bool = False,
    always_make: bool = False,
):
    make_cmd = ["make"]
    if ignore_batch_errors:
        make_cmd += ["-k"]
    if always_make:
        make_cmd += ["--always-make"]
    make_cmd += [
        f"{env.results_subdir}/{binary_base(t)}{ext}" for t, ext in make_targets
    ]

    env_vars = {k: v for k, v in os.environ.items() if k.startswith("LIFTER_EVAL_")}

    hostname = None
    if any(
        t.subject == "sendmail" and ext.endswith(".errno") for t, ext in make_targets
    ):
        hostname = "test.com"

    return env.make_cmd(make_cmd, env=env_vars, hostname=hostname)


_icx_image_suffix = ".icx"


def _target_image_traits(t: Target, ext: str):
    return t.isa, t.os, t.compiler, t.flags, ext


def _image(
    isa: ISA,
    os: OS,
    compiler: Compiler,
    flags: Union[Optimization, LLVMObfuscation],
    ext: str,
):
    if ext in [".dyninst.rewritten", ".dyninst.afl"]:
        suffix = "dyninst"
    elif ext in [".e9patch.rewritten", ".e9patch.afl"]:
        suffix = "e9patch"
    elif ext in [".egalito.rewritten", ".egalito.afl"]:
        suffix = "egalito"
    elif ext in [".revng.rewritten"]:
        suffix = "revng"
    elif ext == ".zipr.rewritten":
        suffix = "zipr"
    elif ext == ".zipr.afl":
        suffix = "zafl"
    elif ext in [".ddisasm.S", ".ddisasm.att.S"]:
        suffix = ""
    else:
        isa_tag = isa.value
        suffix = f"build:{isa_tag}.{os.value}"
        if compiler == Compiler.icx:
            suffix += _icx_image_suffix
        elif is_binary_target(ext) and flags in LLVMObfuscation:
            suffix += ".ollvm"
    result = "registry.gitlab.com/grammatech/lifter-eval"
    if suffix:
        result += "/" + suffix
    return result


def _check_pie_and_isa(target: Target, env: TargetEnv, dry_run: bool):
    print(f"checking the resulting binary...")

    result_bin = f"{env.results_subdir}/" + binary_name(target)
    cmd = env.make_cmd(["file", result_bin])
    print_cmd(cmd)
    if dry_run:
        return
    output = subprocess.check_output(cmd)

    match = re.search(rb"ELF (32|64)-bit LSB\s+([^,]+),\s+([^,]+)", output)
    if match is None:
        raise Exception("unexpected file-checking output:\n" + output.decode())

    bits = int(match.group(1).decode())
    if bits != _isa_bits(target.isa):
        raise Exception(f"unexpected resulting architecture: {bits}")

    pie_substr = match.group(2).decode()
    pie = {"executable": Pie.nopie, "shared object": Pie.pie}.get(pie_substr)
    if pie is None:
        raise Exception(f"unknown file's pie format: {pie_substr}")
    if pie != target.pie:
        raise Exception(f"unexpected resulting pie: {pie.value}")

    isa_substr = match.group(3).decode()
    isa = {
        "x86-64": ISA.x64,
        "Intel 80386": ISA.x86,
        "ARM aarch64": ISA.arm64,
        "ARM": ISA.arm,
    }.get(isa_substr)
    if isa is None:
        raise Exception(f"unknown file's isa format: {isa_substr}")
    if isa != target.isa:
        raise Exception(f"unexpected resulting isa: {isa.value}")


def _isa_bits(isa: ISA):
    if isa in [ISA.x86, ISA.arm]:
        return 32
    return 64


def as_bash_args(cmds):
    return ["bash", "-x", "-c", " && ".join(cmds)]


def _prepare_volume(isa: ISA, os: OS, image: Optional[str]):
    tasks: List[Task] = []

    name = _sandbox_volume(isa, os)
    cmd = ["docker", "volume", "ls", "--filter", f"name={name}"]
    print_cmd(cmd)
    output = subprocess.check_output(cmd, text=True)
    if name in output:
        print(f"using existing sandbox volume: {name}")
        return tasks

    image = image or _image(isa, os, Compiler.gcc, Optimization._0, BINARY_EXT)
    volume_tasks = create_sandbox_volume(name, image)
    tasks.extend(volume_tasks)

    # Build one binary for each subject.
    # Use a temporary directory to avoid touching the reference binaries
    env = TargetEnv(image, name, results_volume=tempfile.mkdtemp())
    for subject in SANDBOX_SUBJECTS:
        spec = CollectionSpec([isa], [os], strip_options=[Strip.nostrip])
        targets, _ = collect_targets([subject], spec)
        if targets:
            any_target = targets[0]
            make_targets = [(any_target, BINARY_EXT)]
            cmd = _make_cmd(make_targets, env)
            tasks.append(Task(cmd, dependencies=volume_tasks))
    return tasks


def create_sandbox_volume(volume: str, image: str):
    # clone current repo into volume
    env = TargetEnv(image, results_volume=volume)
    cmds = [
        env.make_cmd(
            [
                "git",
                "clone",
                "--single-branch",
                "--depth",
                "1",
                "--no-checkout",
                f"file://{env.root_dir}",
                env.results_dir(),
            ]
        )
    ]

    # update submodules
    submodules = itertools.chain(
        *[_subject_git_submodules(s) for s in SANDBOX_SUBJECTS]
    )
    submodules_cmd = ["git", "submodule", "update", "--init"] + [
        f"subjects/{s}" for s in submodules
    ]

    # LFS can be fetched from the remote only
    checkout_commands = [
        ["git", "lfs", "fetch", "https://gitlab.com/GrammaTech/lifter-eval.git"],
        ["git", "checkout"],
    ]
    env = TargetEnv(image, volume)
    cmds.extend(env.make_cmd(cmd) for cmd in checkout_commands + [submodules_cmd])

    return serial_tasks_from_commands(
        cmds, description=f"creating sandbox volume: {volume}"
    )


if __name__ == "__main__":
    main()
