#!/usr/bin/env python3
import argparse
from collections import defaultdict
from functools import partial
import os
from pathlib import Path
import subprocess
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

sys.path.append(str(Path(__file__).absolute().parent.parent / "src"))
from lifter_eval.cli import (
    add_target_options,
    add_docker_options,
    combined_subjects,
    docker_options,
)
from lifter_eval.docker import DockerImage, RESULTS_SUBDIR, PrebuiltDockerImage, Runner
from lifter_eval.subject import (
    make_afl_fuzz_process,
    make_build_process,
    make_eval_process,
    make_smoke_process,
)
from lifter_eval.subject_properties import (
    check_isa_bash_snippet,
    check_pie_bash_snippet,
)
from lifter_eval.target import (
    MakeTargetT,
    Target,
    binary_base,
    binary_name,
    collect_targets,
    exclusive_tag,
    group_targets_by_runner,
    is_binary_target,
    is_target_exclusive_for_subject_sandbox,
    parse_eval_target,
    parse_smoke_target,
)
from lifter_eval.traits import Spec, Strip
from lifter_eval.parallelize import (
    Mutex,
    Process,
    ProcessScheduler,
    Task,
    hook_process_exit_code,
    print_cmd,
    run_tasks,
)


def _parse_args():
    parser = argparse.ArgumentParser(description="Run make")
    add_docker_options(parser)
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
        "--build-images",
        action="store_true",
        default=False,
        help="rebbuild required docker images",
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
    spec = Spec(
        opts.isa,
        opts.os,
        opts.compiler,
        opts.pie,
        opts.optimize,
        opts.obfuscate,
        opts.strip,
    )
    docker_opts = docker_options(opts)
    targets, skipped = collect_targets(combined_subjects(opts), spec, docker_opts)
    if opts.single_target:
        targets = _single_subject_target_per_sandbox(targets, skipped)

    grouped_targets = group_targets_by_runner(
        targets,
        opts.target_ext,
        opts.batch,
        PrebuiltDockerImage(opts.image) if opts.image else None,
    )
    tasks = ScheduledTasks(
        opts.max_containers,
        opts.ignore_batch_errors,
        opts.always_make,
        opts.build_images,
        opts.dry_run,
    )
    _schedule_tasks(grouped_targets, tasks)
    tasks.run(skipped)


def _single_subject_target_per_sandbox(
    targets: Sequence[Target], skipped: List[Target]
) -> List[Target]:
    result = []
    unique = set()
    for t in targets:
        skip = False
        for key in (
            t.properties.docker_volumes
            if t.properties.env.docker_options()
            else [t.subject]
        ):
            if key in unique:
                skip = True
            else:
                unique.add(key)
        if skip:
            skipped.append(t)
        else:
            result.append(t)
    return result


class ScheduledTasks:
    def __init__(
        self,
        max_containers: int,
        ignore_batch_errors: bool,
        always_make: bool,
        build_images: bool,
        dry_run: bool,
    ):
        self.__max_containers = max_containers
        self.__ignore_batch_errors = ignore_batch_errors
        self.__always_make = always_make
        self.__build_images = build_images
        self.__dry_run = dry_run
        self.__tasks: List[Task] = []
        self.__image_build_tasks: Dict[str, Task] = {}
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
        handle_exit_code = partial(self.__handle_make_result, make_targets, runner)
        task_dependencies = self.__dependencies(runner.image())
        if dependencies:
            task_dependencies.extend(dependencies)

        result = Task(
            Process(cmd, handle_exit_code=handle_exit_code),
            mutex=mutex,
            dependencies=task_dependencies,
        )
        self.__tasks.append(result)
        return result

    def schedule_python_task(
        self,
        t: Target,
        ext: str,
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

        process = make_process(t.properties, binary_base(t) + src_ext)
        handle_exit_code = partial(self.__handle_python_result, (t, ext))
        result = Task(
            hook_process_exit_code(process, handle_exit_code),
            mutex=mutex,
            dependencies=self.__dependencies(t.properties.building_image),
        )
        self.__tasks.append(result)
        return result

    def run(self, skipped: List[Target]):
        if self.__dry_run:
            for t in self.__tasks:
                t.dry_run()
        else:
            run_tasks(self.__tasks, ProcessScheduler(self.__max_containers))

        if self.__ok:
            print("successful targets:\n" + _format_grouped_targets(self.__ok))
        if skipped:
            print("skipped subjects:\n" + "\n".join(map(binary_base, skipped)))
        if self.__failed:
            print("failed targets:\n" + _format_grouped_targets(self.__failed))
        else:
            print("All subjects are OK!")

    def __dependencies(self, image: DockerImage):
        if not self.__build_images:
            return []
        return [self.__build_image(image)]

    def __build_image(self, image: DockerImage) -> Task:
        image_name = image.name
        result = self.__image_build_tasks.get(image_name)
        if result is None:
            if base_image := image.base_image:
                dependencies = self.__build_image(base_image)
            else:
                dependencies = []
            result = Task(image.build(), dependencies=dependencies)
            self.__tasks.append(result)
            self.__image_build_tasks[image_name] = result
        return result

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
                if _check_pie_and_isa(t, runner, self.__dry_run):
                    self.__handle_ok((t, ext))
                else:
                    self.__handle_failed([(t, ext)], "unexpected resulting pie or isa")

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

    # Binary stripping is implemented in Makefile so such tasks should go after the binaries are built.
    makefile_targets: List[MakeTargetT] = []
    python_tasks: List[Task] = []
    for t, ext in subject_targets:
        if t.strip == Strip.strip and is_binary_target(ext):
            makefile_targets.append((t, ext))
        else:
            python_tasks.append(tasks.schedule_python_task(t, ext, mutex))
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

    # split .elf/.func/.errno targets and group them by subject/sandbox
    exclusive_targets: Dict[str, List[MakeTargetT]] = defaultdict(list)

    for runner, grouped_targets in run_targets:
        other_targets: List[MakeTargetT] = []
        for target, ext in grouped_targets:
            if is_target_exclusive_for_subject_sandbox(ext):
                group = exclusive_targets[exclusive_tag(target)]
            else:
                group = other_targets
            group.append((target, ext))

        if other_targets:
            tasks.schedule_makefile_task(other_targets, runner)

    for tag, subject_targets in exclusive_targets.items():
        mutex = exclusive_groups[tag]
        _split_python_and_makefile_tasks(subject_targets, runner, mutex, tasks)


def _format_grouped_targets(grouped_targets: Sequence[MakeTargetT]):
    return "\n".join([binary_base(t) + ext for t, ext in grouped_targets])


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
    return runner.make_cmd(make_cmd, env=env_vars)


def _result_target_path(t: Target, ext: str):
    return f"{RESULTS_SUBDIR}/{binary_base(t)}{ext}"


def _check_pie_and_isa(target: Target, runner: Runner, dry_run: bool) -> bool:
    print(f"checking the resulting binary...")

    result_bin = Path(RESULTS_SUBDIR) / binary_name(target)
    check_snippet = (
        check_pie_bash_snippet(result_bin, target.pie)
        + "; "
        + check_isa_bash_snippet(result_bin, target.isa)
    )
    cmd = runner.make_cmd(["bash", "-e", "-c", check_snippet])
    print_cmd(cmd)
    return dry_run or subprocess.run(cmd).returncode == 0


if __name__ == "__main__":
    main()
