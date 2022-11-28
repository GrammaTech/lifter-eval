import argparse
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Type

from .parallelize import Process, Task, run_tasks
from .subject import Env, Subject, SubjectProperties
from .target import (
    ISA,
    OS,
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
    parser.set_defaults(func=partial(_handle_build, parser, default_optimize, properties))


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


def _subject_from_args(args, traits, properties: Type[SubjectProperties]):
    subject = Subject(properties(Env(traits)))
    build_volume = (
        sandbox_volume(traits.isa, traits.os) if args.sandbox_volume else None
    )
    env = TargetEnv(subject.building_image().name, build_volume)
    return subject, env


def _handle_build(parser, default_optimize: Optimization, properties: Type[SubjectProperties], args):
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
    subject, env = _subject_from_args(args, traits, properties)
    _run_process(args, subject.build(env, args.strip))


def _handle_smoke(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    subject, env = _subject_from_args(args, traits, properties)
    _run_process(args, subject.smoke(env, Path(args.binary)))


def _handle_eval(properties: Type[SubjectProperties], args):
    traits = Traits(args.isa, args.os, args.compiler)
    subject, env = _subject_from_args(args, traits, properties)
    _run_process(args, subject.evaluate(env, Path(args.binary)))


def _run_process(args, process: Process):
    def handle_exit_code(code):
        if process.handle_exit_code:
            process.handle_exit_code(code)
        exit(code)

    task = Task(
        process.cmd,
        process.input,
        handle_exit_code,
        description=process.description,
    )
    if args.dry_run:
        task.dry_run()
    else:
        run_tasks([task])
