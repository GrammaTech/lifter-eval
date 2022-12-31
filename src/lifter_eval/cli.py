import argparse
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Type

from .parallelize import Process, Task, run_tasks
from .subject import (
    DockerOptions,
    SubjectProperties,
    make_afl_fuzz_process,
    make_build_process,
    make_eval_process,
    make_smoke_process,
)
from .target import (
    ISA,
    OS,
    REPO_ROOT,
    Compiler,
    LLVMObfuscation,
    Optimization,
    Pie,
    Target,
    TargetEnv,
    Traits,
    binary_name,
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
    if properties.evaluate:
        _add_eval_parser(subparsers, properties)
    if properties.afl_fuzz: # type: ignore [truthy-function]
        _add_afl_parser(subparsers, properties)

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


def _add_afl_parser(subparsers, properties: Type[SubjectProperties]):
    parser = subparsers.add_parser(
        "afl-fuzz", help=f"run AFL for '{properties.name}' binary"
    )
    _add_isa_os_compiler_options(parser)
    parser.add_argument(
        "binary",
        help="binary path to test",
    )
    parser.set_defaults(func=partial(_handle_afl, properties))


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
    target = Target(properties.name, traits)
    target_path = REPO_ROOT / TargetEnv.results_subdir / binary_name(target)
    _run_process(
        args,
        make_build_process(
            traits, target_path, properties, _docker_opts(traits, args)
        ),
    )


def _docker_opts(traits: Traits, args):
    if args.current_env:
        return None
    result = DockerOptions()
    if args.sandbox_volume:
        result.sandbox_volume = sandbox_volume(traits.isa, traits.os)
    return result


def _handle_smoke(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    _run_process(
        args,
        make_smoke_process(
            traits, Path(args.binary), properties, _docker_opts(traits, args)
        ),
    )


def _handle_eval(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    _run_process(
        args,
        make_eval_process(
            traits, Path(args.binary), properties, _docker_opts(traits, args)
        ),
    )


def _handle_afl(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    _run_process(
        args,
        make_afl_fuzz_process(
            traits, Path(args.binary), properties, _docker_opts(traits, args)
        ),
    )


def _run_process(args, process: Process):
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
