#!/usr/bin/env python3
import argparse
from collections import defaultdict
from functools import partial
from importlib.util import module_from_spec, spec_from_file_location
import itertools
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Type

sys.path.append(str(Path(__file__).absolute().parent.parent / "src"))
from lifter_eval.cli import add_volume_options, enum_help
from lifter_eval.subject import (
    DockerOptions,
    SubjectProperties,
    make_afl_fuzz_process,
    make_build_process,
    make_eval_process,
    make_smoke_process,
)
from lifter_eval.target import (
    BINARY_EXT,
    ISA,
    OS,
    REPO_ROOT,
    Compiler,
    DockerImage,
    LLVMObfuscation,
    MakeTargetT,
    Optimization,
    Pie,
    Strip,
    Target,
    TargetEnv,
    Traits,
    binary_base,
    binary_name,
    generic_build_image,
    group_targets_by_env,
    is_binary_target,
    parse_eval_target,
    parse_smoke_target,
    sandbox_volume,
)

from lifter_eval.parallelize import (
    Mutex,
    ProcessScheduler,
    Task,
    TaskState,
    print_cmd,
    run_tasks,
    serial_tasks_from_commands,
)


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
    add_volume_options(parser)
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
        opts.batch,
        opts.image,
    )
    tasks = ScheduledTasks(
        opts.max_containers, opts.ignore_batch_errors, opts.always_make, opts.dry_run
    )
    _schedule_tasks(env_targets, tasks)
    tasks.run(skipped)


SUBJECTS_DIR = REPO_ROOT / "subjects"


def all_subjects():
    result = []
    for f in os.listdir(SUBJECTS_DIR):
        name, ext = os.path.splitext(f)
        if ext == ".sh":
            result.append(name)
    result.sort()
    return result


class CollectionSpec:
    def __init__(
        self,
        isas: Optional[List[ISA]] = None,
        os_list: Optional[List[OS]] = None,
        compilers: Optional[List[Compiler]] = None,
        pie_options: Optional[List[Pie]] = None,
        optimizations: Optional[List[Optimization]] = None,
        obfuscations: Optional[List[LLVMObfuscation]] = None,
        strip_options: Optional[List[Strip]] = None,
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
    subjects: List[str], spec: Optional[CollectionSpec] = None
) -> Tuple[List[Target], List[Target]]:
    targets: List[Target] = []
    skipped: List[Target] = []
    spec = spec or CollectionSpec()
    for args in itertools.product(
        subjects,
        spec.isas,
        spec.os_list,
        spec.compilers,
        spec.pie_options,
        itertools.chain(spec.optimizations, spec.obfuscations),
        spec.strip_options,
    ):
        t = Target(args[0], Traits(*args[1:-1]), args[-1])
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


def _single_subject_target_per_sandbox(
    targets: Sequence[Target], use_sandbox_volume: bool, skipped: List[Target]
) -> List[Target]:
    result = []
    unique = set()
    for t in targets:
        key = (
            (sandbox_volume(t.isa, t.os), t.subject)
            if use_sandbox_volume
            else t.subject
        )
        if key in unique:
            skipped.append(t)
        else:
            unique.add(key)
            result.append(t)
    return result


def _prepare_sandbox_volumes(targets: Sequence[Target], opts):
    unique_isa_os = set([(t.isa, t.os) for t in targets])
    tasks = list(
        itertools.chain(
            *[_prepare_volume(*isa_os, opts.image) for isa_os in unique_isa_os]
        )
    )
    _run_tasks(tasks, opts.max_containers, opts.dry_run)
    if any(t.state() == TaskState.FAILED for t in tasks):
        raise Exception("there were errors while preparing sandbox volumes")


def _run_tasks(tasks: Sequence[Task], max_containers: int, dry_run: bool):
    if dry_run:
        for t in tasks:
            t.dry_run()
    else:
        run_tasks(tasks, ProcessScheduler(max_containers))


def _subject_git_submodules(subject: str):
    special_cases = {
        "nginx": ["nginx", "nginx-tests"],
        "poppler": ["poppler", "poppler_test"],
    }
    return special_cases.get(subject, [subject])


class ScheduledTasks:
    def __init__(
        self,
        max_containers: int,
        ignore_batch_errors: bool,
        always_make: bool,
        dry_run: bool,
    ):
        self.__max_containers = max_containers
        self.__ignore_batch_errors = ignore_batch_errors
        self.__always_make = always_make
        self.__dry_run = dry_run
        self.__tasks: List[Task] = []
        self.__ok: List[MakeTargetT] = []
        self.__failed: List[MakeTargetT] = []

    def schedule_makefile_task(
        self,
        make_targets: Iterable[MakeTargetT],
        env: TargetEnv,
        mutex: Optional[Mutex] = None,
        dependencies: Optional[List[Task]] = None,
    ):
        cmd = _make_cmd(
            make_targets, env, self.__ignore_batch_errors, self.__always_make
        )
        result = Task(
            cmd,
            handle_exit_code=partial(self.__handle_make_result, make_targets, env),
            mutex=mutex,
            dependencies=dependencies,
        )
        self.__tasks.append(result)
        return result

    def schedule_python_task(
        self,
        t: Target,
        ext: str,
        props: Type[SubjectProperties],
        env: TargetEnv,
        mutex: Mutex,
    ) -> Task:
        src_ext: Optional[str] = ext
        if is_binary_target(ext):
            assert t.strip == Strip.nostrip
            make_process = make_build_process
        elif src_ext := parse_smoke_target(ext):
            if src_ext.endswith(".afl"):
                make_process = make_afl_fuzz_process
            else:
                make_process = make_smoke_process
        elif src_ext := parse_eval_target(ext):
            make_process = make_eval_process

        assert src_ext is not None

        traits = Traits(t.isa, t.os, t.compiler, t.pie, t.flags)
        target_path = REPO_ROOT / _result_target_path(t, src_ext)
        docker_opts = DockerOptions(sandbox_volume=env.sandbox_volume())
        process = make_process(traits, target_path, props, docker_opts)
        result = Task(
            process.cmd,
            process.input,
            handle_exit_code=partial(self.__handle_python_result, (t, ext)),
            mutex=mutex,
        )
        self.__tasks.append(result)
        return result

    def run(self, skipped: List[Target]):
        _run_tasks(self.__tasks, self.__max_containers, self.__dry_run)

        if self.__ok:
            print("successful targets:\n" + _format_grouped_targets(self.__ok))
        if skipped:
            print("skipped subjects:\n" + "\n".join(map(binary_base, skipped)))
        if self.__failed:
            print("failed targets:\n" + _format_grouped_targets(self.__failed))
        else:
            print("All subjects are OK!")

    def __handle_failed(self, targets: Iterable[MakeTargetT], msg: str):
        self.__failed.extend(targets)
        print(f"failed: {msg}")

    def __handle_ok(self, make_target: MakeTargetT):
        self.__ok.append(make_target)
        print("OK!")

    def __handle_make_result(
        self,
        targets: Iterable[MakeTargetT],
        env: TargetEnv,
        exit_code: int,
    ):
        if exit_code:
            self.__handle_failed(targets, f"make's error code: {exit_code}")
            return

        for t, ext in targets:
            if is_binary_target(ext):
                try:
                    _check_pie_and_isa(t, env, self.__dry_run)
                except Exception as x:
                    self.__handle_failed([(t, ext)], str(x))
                else:
                    self.__handle_ok((t, ext))

    def __handle_python_result(
        self,
        make_target: MakeTargetT,
        exit_code: int,
    ):
        if exit_code:
            self.__handle_failed([make_target], f"error code: {exit_code}")
        else:
            self.__handle_ok(make_target)


def _split_python_and_makefile_tasks(
    subject_targets: List[MakeTargetT],
    env: TargetEnv,
    mutex: Mutex,
    tasks: ScheduledTasks,
):
    assert len(subject_targets)
    subject = next(iter(subject_targets))[0].subject
    assert not any(t.subject != subject for t, _ in subject_targets)

    py_path = SUBJECTS_DIR / (subject + ".py")
    if not py_path.exists():
        tasks.schedule_makefile_task(subject_targets, env, mutex)
        return

    spec = spec_from_file_location(subject, py_path)
    if spec is None or spec.loader is None:
        raise Exception(f"cannot get python module spec from '{py_path}'")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    props: Type[SubjectProperties] = module.Properties

    # Binary stripping is implemented in Makefile so such tasks should go after the binaries are built.
    makefile_targets: List[MakeTargetT] = []
    python_tasks: List[Task] = []
    for t, ext in subject_targets:
        if t.strip == Strip.strip and is_binary_target(ext):
            makefile_targets.append((t, ext))
        else:
            python_tasks.append(tasks.schedule_python_task(t, ext, props, env, mutex))
    if makefile_targets:
        tasks.schedule_makefile_task(makefile_targets, env, dependencies=python_tasks)


def _schedule_tasks(
    env_targets: Iterable[Tuple[TargetEnv, List[MakeTargetT]]],
    tasks: ScheduledTasks,
):
    # Group targets by a subject - the same subject targets (.elf)
    # cannot be built in parallel with different options in the same sandbox
    exclusive_groups: Dict[str, Mutex] = defaultdict(Mutex)

    for env, grouped_targets in env_targets:
        # split .elf/.func/.errno targets and group them by subject/sandbox
        exclusive_targets: Dict[str, List[MakeTargetT]] = defaultdict(list)
        other_targets: List[MakeTargetT] = []
        for target, ext in grouped_targets:
            if is_target_exclusive_for_subject_sandbox(ext):
                group = exclusive_targets[_exclusive_target_tag(target, env)]
            else:
                group = other_targets
            group.append((target, ext))

        if other_targets:
            tasks.schedule_makefile_task(other_targets, env)
        for tag, subject_targets in exclusive_targets.items():
            mutex = exclusive_groups[tag]
            _split_python_and_makefile_tasks(subject_targets, env, mutex, tasks)


def _exclusive_target_tag(t: Target, env: TargetEnv):
    result = t.subject
    bv = env.sandbox_volume()
    if bv:
        result += f".{bv}"
    return result


def _format_grouped_targets(grouped_targets):
    return "\n".join([binary_base(t) + ext for t, ext in grouped_targets])


def is_target_exclusive_for_subject_sandbox(ext: str):
    return any(
        f(ext) for f in [is_binary_target, parse_smoke_target, parse_eval_target]
    )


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
    make_cmd += [_result_target_path(t, ext) for t, ext in make_targets]

    env_vars = {k: v for k, v in os.environ.items() if k.startswith("LIFTER_EVAL_")}

    hostname = None
    if any(
        t.subject == "sendmail" and parse_smoke_target(ext) for t, ext in make_targets
    ):
        hostname = "test.com"

    return env.make_cmd(make_cmd, env=env_vars, hostname=hostname)


def _result_target_path(t: Target, ext: str):
    return f"{TargetEnv.results_subdir}/{binary_base(t)}{ext}"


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


def _prepare_volume(isa: ISA, os: OS, image: Optional[str]):
    tasks: List[Task] = []

    name = sandbox_volume(isa, os)
    cmd = ["docker", "volume", "ls", "--filter", f"name={name}"]
    print_cmd(cmd)
    output = subprocess.check_output(cmd, text=True)
    if name in output:
        print(f"using existing sandbox volume: {name}")
        return tasks

    image = image or generic_build_image(
        isa, os, Compiler.gcc, Optimization._0, BINARY_EXT
    )
    volume_tasks = create_sandbox_volume(name, image)
    tasks.extend(volume_tasks)

    # Build one binary for each subject.
    env = TargetEnv(image, name)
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
    REMOTE_REPO = "https://gitlab.com/GrammaTech/lifter-eval.git"

    # clone current repo into volume
    env = TargetEnv(image, volume)
    cmds = [
        env.make_cmd(
            [
                "git",
                "clone",
                "--single-branch",
                "--depth",
                "1",
                "--no-checkout",
                REMOTE_REPO,
                env.root_dir,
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
        ["git", "lfs", "fetch", REMOTE_REPO],
        ["git", "checkout"],
    ]
    env = TargetEnv(image, volume)
    cmds.extend(env.make_cmd(cmd) for cmd in checkout_commands + [submodules_cmd])

    return serial_tasks_from_commands(
        cmds, description=f"creating sandbox volume: {volume}"
    )


if __name__ == "__main__":
    main()
