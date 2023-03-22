from argparse import ArgumentParser
from enum import Enum
from functools import partial
from pathlib import Path
from typing import List, Sequence, Type, Union

from .docker import HOST_RESULTS, DockerOptions, sandbox_volume
from .parallelize import Process, Task, run_tasks
from .subject import (
    SubjectProperties,
    all_subjects,
    make_afl_fuzz_process,
    make_build_process,
    make_eval_process,
    make_properties,
    make_smoke_process,
)
from .target import Target, binary_name
from .traits import ISA, OS, Compiler, LLVMObfuscation, Optimization, Pie, Strip, Traits


def enum_help(e: Union[Type[Enum], Sequence[Enum]]):
    return "{%s}" % ",".join(v.value for v in e)


def add_volume_options(parser: ArgumentParser):
    parser.add_argument(
        "--sandbox-volume",
        action="store_true",
        help="use a separate docker volume as a sandbox for each ISA/OS"
        f" ('{sandbox_volume(ISA.x64, OS.ubuntu20)}')"
        " otherwise use the current directory",
    )


def add_options_no_target(parser: ArgumentParser):
    parser.add_argument("--isa", nargs="+", default=[], help=enum_help(ISA), type=ISA)
    parser.add_argument("--os", nargs="+", default=[], help=enum_help(OS), type=OS)
    parser.add_argument(
        "--subject",
        nargs="+",
        default=all_subjects(),
        help="subject(s), all by default: %(default)s",
    )
    parser.add_argument(
        "--ignore-subject",
        nargs="+",
        default=[],
        help="ignore subject(s), useful to filter the default (all) subjects set",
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


def combined_subjects(opts) -> List[str]:
    exclude = set(opts.ignore_subject)
    result = list(filter(lambda x: x not in exclude, opts.subject))
    if len(result) == 0:
        raise Exception("empty subjects list")
    return result


def add_target_options(parser: ArgumentParser):
    add_options_no_target(parser)
    parser.add_argument("target_ext", nargs="+", type=str, help="target extension(s)")


def parse_subject_args(prop_cls: Type[SubjectProperties]):
    parser = ArgumentParser(description=f"build/test '{prop_cls.name}'")
    subparsers = parser.add_subparsers(
        dest="action", required=True, help="specify one of these actions"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="only print what is going to be run",
    )

    _add_image_parser(subparsers, prop_cls)
    _add_build_parser(subparsers, prop_cls)
    _add_smoke_parser(subparsers, prop_cls)

    # "evaluate" is disabled by default, check if it was overridden (to enable)
    if prop_cls.evaluate != SubjectProperties.evaluate:
        _add_eval_parser(subparsers, prop_cls)

    # "afl-fuzz" is enabled by default, check if it was overridden (to disable: `afl_fuzz = ""`)
    if prop_cls.afl_fuzz:  # type: ignore [truthy-function]
        _add_afl_parser(subparsers, prop_cls)

    result = parser.parse_args()
    result.func(result)


def _add_image_parser(subparsers, prop_cls: Type[SubjectProperties]):
    parser = subparsers.add_parser("image", help=f"build docker image")
    _add_image_traits_options(parser)
    parser.set_defaults(func=partial(_handle_image, parser, prop_cls))


DEFAULT_OPTIMIZE = Optimization._0


def _add_build_parser(subparsers, prop_cls: Type[SubjectProperties]):
    parser = subparsers.add_parser("build", help=f"build binary")
    _add_docker_options(parser)
    _add_image_traits_options(parser)

    parser.add_argument(
        "--optimize",
        help=f"{enum_help(Optimization)}, default: {DEFAULT_OPTIMIZE.value}",
        type=Optimization,
    )

    parser.add_argument(
        "--pie",
        default=Pie.pie,
        help=f"{enum_help(Pie)}, default: {Pie.pie.value}",
        type=Pie,
    )
    parser.set_defaults(func=partial(_handle_build, parser, prop_cls))


def _add_smoke_parser(subparsers, prop_cls: Type[SubjectProperties]):
    parser = subparsers.add_parser(
        "smoke-test", help=f"smoke-test '{prop_cls.name}' binary"
    )
    _add_docker_options(parser)
    _add_image_traits_options(parser)
    parser.add_argument(
        "binary",
        help="binary path to test",
    )
    parser.set_defaults(func=partial(_handle_smoke, parser, prop_cls))


def _add_eval_parser(subparsers, prop_cls: Type[SubjectProperties]):
    parser = subparsers.add_parser(
        "evaluate", help=f"run functional tests for '{prop_cls.name}' binary"
    )
    _add_docker_options(parser)
    _add_image_traits_options(parser)
    parser.add_argument(
        "binary",
        help="binary path to test",
    )
    parser.set_defaults(func=partial(_handle_eval, parser, prop_cls))


def _add_afl_parser(subparsers, prop_cls: Type[SubjectProperties]):
    parser = subparsers.add_parser(
        "afl-fuzz", help=f"run AFL for '{prop_cls.name}' binary"
    )
    _add_docker_options(parser)
    _add_image_traits_options(parser)
    parser.add_argument(
        "binary",
        help="binary path to test",
    )
    parser.set_defaults(func=partial(_handle_afl, parser, prop_cls))


def _add_docker_options(parser: ArgumentParser):
    parser.add_argument(
        "--current-env",
        action="store_true",
        default=False,
        help="use current environment as is, do not use docker containers",
    )


def _add_image_traits_options(parser: ArgumentParser):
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
    parser.add_argument(
        "--obfuscate",
        help=f"{enum_help(LLVMObfuscation)}, assumes --compiler={Compiler.clang.value}",
        type=LLVMObfuscation,
    )


def _handle_image(parser: ArgumentParser, prop_cls: Type[SubjectProperties], args):
    traits = _image_traits(parser, args, DEFAULT_OPTIMIZE)
    properties = make_properties(traits, prop_cls, DockerOptions())
    properties.building_image.build(dry_run=args.dry_run)


def _handle_build(parser: ArgumentParser, prop_cls: Type[SubjectProperties], args):
    optimize = DEFAULT_OPTIMIZE
    if args.optimize:
        if args.obfuscate:
            parser.error('"--optimize" cannot be used togeter with "--obfuscate".')
        optimize = args.optimize

    traits = _image_traits(parser, args, optimize)
    traits.pie = args.pie

    target = Target(prop_cls.name, traits)
    target_path = HOST_RESULTS / binary_name(target)
    _run_process(
        args,
        make_build_process(traits, target_path, prop_cls, _docker_opts(args)),
    )


def _image_traits(parser: ArgumentParser, args, default_optimize: Optimization):
    if args.obfuscate:
        if args.compiler != Compiler.clang:
            parser.error('"--obfuscate" can be used only with --compiler=clang.')

    return Traits(
        args.isa,
        args.os,
        args.compiler,
        flags=args.obfuscate or default_optimize,
    )


def _docker_opts(args):
    return None if args.current_env else DockerOptions()


def _handle_smoke(parser: ArgumentParser, prop_cls: Type[SubjectProperties], args):
    traits = _image_traits(parser, args, DEFAULT_OPTIMIZE)
    _run_process(
        args,
        make_smoke_process(traits, Path(args.binary), prop_cls, _docker_opts(args)),
    )


def _handle_eval(parser: ArgumentParser, prop_cls: Type[SubjectProperties], args):
    traits = _image_traits(parser, args, DEFAULT_OPTIMIZE)
    _run_process(
        args,
        make_eval_process(traits, Path(args.binary), prop_cls, _docker_opts(args)),
    )


def _handle_afl(parser: ArgumentParser, prop_cls: Type[SubjectProperties], args):
    traits = _image_traits(parser, args, DEFAULT_OPTIMIZE)
    _run_process(
        args,
        make_afl_fuzz_process(traits, Path(args.binary), prop_cls, _docker_opts(args)),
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
