#!/usr/bin/env python3
import argparse
from collections import defaultdict
from functools import partial
import itertools
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Type

sys.path.append(str(Path(__file__).absolute().parent.parent / "src"))
from lifter_eval.cli import add_target_options, add_volume_options
from lifter_eval.docker import (
    DockerOptions,
    DOCKER_ROOT,
    HOST_ROOT,
    RESULTS_SUBDIR,
    Runner,
    sandbox_volume,
)
from lifter_eval.subject import (
    SO_SUBJECTS,
    SubjectProperties,
    make_afl_fuzz_process,
    make_build_process,
    make_eval_process,
    make_smoke_process,
    try_load_properties,
)
from lifter_eval.target import (
    BINARY_EXT,
    CollectionSpec,
    MakeTargetT,
    Target,
    binary_base,
    binary_name,
    collect_targets,
    generic_build_image,
    group_targets_by_runner,
    is_binary_target,
    is_target_exclusive_for_subject_sandbox,
    parse_eval_target,
    parse_smoke_target,
    target_traits,
)
from lifter_eval.traits import Compiler, ISA, OS, Optimization, Pie, Strip
from lifter_eval.parallelize import (
    Mutex,
    ProcessScheduler,
    Task,
    TaskState,
    print_cmd,
    run_tasks,
    serial_tasks_from_commands,
)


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
    grouped_targets = group_targets_by_runner(
        targets,
        opts.target_ext,
        opts.sandbox_volume,
        opts.batch,
        opts.image,
    )
    tasks = ScheduledTasks(
        opts.max_containers, opts.ignore_batch_errors, opts.always_make, opts.dry_run
    )
    _schedule_tasks(grouped_targets, tasks)
    tasks.run(skipped)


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
        runner: Runner,
        mutex: Optional[Mutex] = None,
        dependencies: Optional[List[Task]] = None,
    ):
        cmd = _make_cmd(
            make_targets, runner, self.__ignore_batch_errors, self.__always_make
        )
        result = Task(
            cmd,
            handle_exit_code=partial(self.__handle_make_result, make_targets, runner),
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
        runner: Runner,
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

        traits = target_traits(t)
        target_path = HOST_ROOT / _result_target_path(t, src_ext)
        docker_opts = DockerOptions(sandbox_volume=runner.sandbox_volume())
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
        runner: Runner,
        exit_code: int,
    ):
        if exit_code:
            self.__handle_failed(targets, f"make's error code: {exit_code}")
            return

        for t, ext in targets:
            if is_binary_target(ext):
                try:
                    _check_pie_and_isa(t, runner, self.__dry_run)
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
    runner: Runner,
    mutex: Mutex,
    tasks: ScheduledTasks,
):
    assert len(subject_targets)
    subject = next(iter(subject_targets))[0].subject
    assert not any(t.subject != subject for t, _ in subject_targets)

    props = try_load_properties(subject)
    if props is None:
        tasks.schedule_makefile_task(subject_targets, runner, mutex)
        return

    # Binary stripping is implemented in Makefile so such tasks should go after the binaries are built.
    makefile_targets: List[MakeTargetT] = []
    python_tasks: List[Task] = []
    for t, ext in subject_targets:
        if t.strip == Strip.strip and is_binary_target(ext):
            makefile_targets.append((t, ext))
        else:
            python_tasks.append(
                tasks.schedule_python_task(t, ext, props, runner, mutex)
            )
    if makefile_targets:
        tasks.schedule_makefile_task(
            makefile_targets, runner, dependencies=python_tasks
        )


def _schedule_tasks(
    run_targets: Iterable[Tuple[Runner, List[MakeTargetT]]],
    tasks: ScheduledTasks,
):
    # Group targets by a subject - the same subject targets (.elf)
    # cannot be built in parallel with different options in the same sandbox
    exclusive_groups: Dict[str, Mutex] = defaultdict(Mutex)

    for runner, grouped_targets in run_targets:
        # split .elf/.func/.errno targets and group them by subject/sandbox
        exclusive_targets: Dict[str, List[MakeTargetT]] = defaultdict(list)
        other_targets: List[MakeTargetT] = []
        for target, ext in grouped_targets:
            if is_target_exclusive_for_subject_sandbox(ext):
                group = exclusive_targets[_exclusive_target_tag(target, runner)]
            else:
                group = other_targets
            group.append((target, ext))

        if other_targets:
            tasks.schedule_makefile_task(other_targets, runner)
        for tag, subject_targets in exclusive_targets.items():
            mutex = exclusive_groups[tag]
            _split_python_and_makefile_tasks(subject_targets, runner, mutex, tasks)


def _exclusive_target_tag(t: Target, runner: Runner):
    result = t.subject
    bv = runner.sandbox_volume()
    if bv:
        result += f".{bv}"
    return result


def _format_grouped_targets(grouped_targets):
    return "\n".join([binary_base(t) + ext for t, ext in grouped_targets])


# These subjects require a prebuilt sandbox for evaluation
SANDBOX_SUBJECTS = [
    "lighttpd",
    "nginx",
    "redis",  # functional tests
] + SO_SUBJECTS


def _make_cmd(
    make_targets: Iterable[MakeTargetT],
    runner: Runner,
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

    return runner.make_cmd(make_cmd, env=env_vars, hostname=hostname)


def _result_target_path(t: Target, ext: str):
    return f"{RESULTS_SUBDIR}/{binary_base(t)}{ext}"


def _check_pie_and_isa(target: Target, runner: Runner, dry_run: bool):
    print(f"checking the resulting binary...")

    result_bin = f"{RESULTS_SUBDIR}/" + binary_name(target)
    cmd = runner.make_cmd(["file", result_bin])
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
    runner = Runner(image, name)
    for subject in SANDBOX_SUBJECTS:
        spec = CollectionSpec([isa], [os], strip_options=[Strip.nostrip])
        targets, _ = collect_targets([subject], spec)
        if targets:
            any_target = targets[0]
            make_targets = [(any_target, BINARY_EXT)]
            cmd = _make_cmd(make_targets, runner)
            tasks.append(Task(cmd, dependencies=volume_tasks))
    return tasks


def create_sandbox_volume(volume: str, image: str):
    REMOTE_REPO = "https://gitlab.com/GrammaTech/lifter-eval.git"

    # clone current repo into volume
    runner = Runner(image, volume)
    cmds = [
        runner.make_cmd(
            [
                "git",
                "clone",
                "--single-branch",
                "--depth",
                "1",
                "--no-checkout",
                REMOTE_REPO,
                DOCKER_ROOT,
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
    runner = Runner(image, volume)
    cmds.extend(runner.make_cmd(cmd) for cmd in checkout_commands + [submodules_cmd])

    return serial_tasks_from_commands(
        cmds, description=f"creating sandbox volume: {volume}"
    )


if __name__ == "__main__":
    main()
