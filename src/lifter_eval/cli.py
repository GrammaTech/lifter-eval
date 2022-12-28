import argparse
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Optional, Sequence, Type

from .parallelize import Process, Task, run_tasks
from .subject import Env, Subject, SubjectProperties
from .target import (
    ISA,
    OS,
    REPO_ROOT,
    Compiler,
    LLVMObfuscation,
    Optimization,
    Pie,
    Strip,
    TargetEnv,
    Traits,
    sandbox_volume,
)


def enum_help(e: Type[Enum]):
    return "{%s}" % ",".join(v.value for v in e)


def add_volume_options(parser):
    parser.add_argument(
        "--sandbox-volume",
        action="store_true",
        help="use a separate docker volume as a sandbox for each ISA/OS"
        f" ('{sandbox_volume(ISA.x64, OS.ubuntu20)}')"
        " otherwise use the current directory",
    )


def parse_subject_args(properties: Type[SubjectProperties]):
    parser = argparse.ArgumentParser(description=f"build/test '{properties.name}'")
    subparsers = parser.add_subparsers(
        dest="action", required=True, help="specify one of these actions"
    )

    add_volume_options(parser)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="only print what is going to be run",
    )
    parser.add_argument(
        "--current-env",
        action="store_true",
        default=False,
        help="use current environment as is, do not use docker containers",
    )

    _add_build_parser(subparsers, properties)
    _add_smoke_parser(subparsers, properties)
    _add_eval_parser(subparsers, properties)

    result = parser.parse_args()
    result.func(result)


def _add_build_parser(subparsers, properties: Type[SubjectProperties]):
    parser = subparsers.add_parser("build", help=f"build binary")
    _add_isa_os_compiler_options(parser)

    default_optimize = Optimization._0
    parser.add_argument(
        "--optimize",
        help=f"{enum_help(Optimization)}, default: {default_optimize.value}",
        type=Optimization,
    )

    parser.add_argument(
        "--obfuscate",
        help=f"{enum_help(LLVMObfuscation)}, assumes --compiler={Compiler.clang.value}",
        type=LLVMObfuscation,
    )
    parser.add_argument(
        "--pie",
        default=Pie.pie,
        help=f"{enum_help(Pie)}, default: {Pie.pie.value}",
        type=Pie,
    )
    parser.add_argument(
        "--strip",
        default=Strip.nostrip,
        help=f"{enum_help(Strip)}, default: {Strip.nostrip.value}",
        type=Strip,
    )
    parser.set_defaults(
        func=partial(_handle_build, parser, default_optimize, properties)
    )


def _add_smoke_parser(subparsers, properties: Type[SubjectProperties]):
    parser = subparsers.add_parser(
        "smoke-test", help=f"smoke-test '{properties.name}' binary"
    )
    _add_isa_os_compiler_options(parser)
    parser.add_argument(
        "binary",
        help="binary path to test",
    )
    parser.set_defaults(func=partial(_handle_smoke, properties))


def _add_eval_parser(subparsers, properties: Type[SubjectProperties]):
    parser = subparsers.add_parser(
        "evaluate", help=f"run functional tests for '{properties.name}' binary"
    )
    _add_isa_os_compiler_options(parser)
    parser.add_argument(
        "binary",
        help="binary path to test",
    )
    parser.set_defaults(func=partial(_handle_eval, properties))


def _add_isa_os_compiler_options(parser):
    parser.add_argument(
        "--isa",
        default=ISA.x64,
        help=f"{enum_help(ISA)}, default: {ISA.x64.value}",
        type=ISA,
    )
    parser.add_argument(
        "--os",
        default=OS.ubuntu20,
        help=f"{enum_help(OS)}, default: {OS.ubuntu20.value}",
        type=OS,
    )
    parser.add_argument(
        "--compiler",
        default=Compiler.gcc,
        help=f"{enum_help(Compiler)}, default: {Compiler.gcc.value}",
        type=Compiler,
    )


def _subject_from_args(
    args,
    traits,
    properties: Type[SubjectProperties],
    binary_path: Optional[Path] = None,
):
    shell = ["bash"]
    if args.current_env:
        subject_env = _make_current_env(traits)
    else:
        subject_env = _make_docker_env(traits)

    properties_instance = properties(subject_env)
    if not args.current_env:
        volume = sandbox_volume(traits.isa, traits.os) if args.sandbox_volume else None
        target_env = TargetEnv(properties_instance.building_image.name, volume)
        if binary_path:
            binary_path = target_env.host_path_in_results(binary_path)
        shell = target_env.make_cmd(shell)

    subject = Subject(properties_instance)
    return subject, subject_env, shell, binary_path


def _make_docker_env(traits: Traits):
    return Env(
        traits,
        sandbox_root=Path(TargetEnv.root_dir) / "subjects",
        results_root=TargetEnv.results_dir,
    )


def _make_current_env(traits: Traits):
    return Env(
        traits,
        sandbox_root=REPO_ROOT / "subjects",
        results_root=REPO_ROOT / TargetEnv.results_subdir,
    )


def _handle_build(
    parser, default_optimize: Optimization, properties: Type[SubjectProperties], args
):
    if args.optimize is None:
        args.optimize = default_optimize
    elif args.optimize and args.obfuscate:
        parser.error('"--optimize" cannot be used togeter with "--obfuscate".')

    if args.obfuscate:
        if args.compiler != Compiler.clang:
            parser.error('"--obfuscate" can be used only with --compiler=clang.')

    traits = Traits(
        args.isa, args.os, args.compiler, args.pie, args.optimize or args.obfuscate
    )
    subject, env, shell_cmd, _ = _subject_from_args(args, traits, properties)
    _run_process(args, shell_cmd, subject.build_script(env, args.strip))


def _handle_smoke(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    subject, env, shell_cmd, binary = _subject_from_args(
        args, traits, properties, Path(args.binary)
    )
    _run_process(args, shell_cmd, subject.smoke_script(env, binary))


def _handle_eval(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    subject, env, shell_cmd, binary = _subject_from_args(
        args, traits, properties, Path(args.binary)
    )
    _run_process(args, shell_cmd, subject.evaluate_script(env, binary))


def _run_process(args, shell_cmd: Sequence[str], script: str):
    process = Process(shell_cmd, input=script.encode())

    task = Task(
        process.cmd,
        process.input,
        exit,
        description=process.description,
    )
    if args.dry_run:
        task.dry_run()
    else:
        run_tasks([task])
