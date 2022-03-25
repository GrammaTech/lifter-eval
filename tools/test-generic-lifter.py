from genericpath import exists
import os
import sys
import subprocess
import argparse

DEFAULT_TIMEOUT_S = 10 * 60
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
LIFTER_EVAL_DIR = os.path.abspath(SCRIPT_DIR + "/..")

# Import bin scripts
sys.path.insert(1, LIFTER_EVAL_DIR + "/bin")
import results
from alternate_make import (
    CollectionSpec,
    collect_targets,
    Compiler,
    binary_name,
    ISA,
    Optimization,
    enum_help,
    OS,
)

FAIL_COLOR = "\033[91m"
DEFAULT_COLOR = "\033[0m"

LIFTER_EVAL_ROOT = "/lifter-eval"
DEFAULT_TARGET_DIR = "results"
SUBJECT_DIR = "subjects"
DEFAULT_DOCKER_ARGS = [
    "docker",
    "run",
    "--rm",
    "-it",
    "-w",
    LIFTER_EVAL_ROOT,
    "-v",
    LIFTER_EVAL_DIR + ":" + LIFTER_EVAL_ROOT,
]
LIFTER_EVAL_DOCKER_IMAGE = "registry.gitlab.com/grammatech/lifter-eval/build"
LIFT_OUTPUT_EXT = ".generic.rewritten"
FAIL_RECORD_EXT = ".failed"
TEST_OUTPUT_EXT = LIFT_OUTPUT_EXT + ".errno"


def clean_test_artifacts(target_dir):
    for file in os.listdir(target_dir):
        if file.endswith((LIFT_OUTPUT_EXT, FAIL_RECORD_EXT, TEST_OUTPUT_EXT)):
            os.remove(os.path.join(target_dir, file))


def compile_target_list(subject, spec):
    targets = collect_targets(subject, spec)[0]
    output = []
    for target in targets:
        output.append(binary_name(target))
    return output


def make_target(docker_image, make_args, timeout_s):
    lifter_args = DEFAULT_DOCKER_ARGS.copy()
    lifter_args.extend([docker_image, "make"])
    lifter_args.extend(make_args)
    make_success = True
    try:
        subprocess.run(lifter_args, check=True, timeout=timeout_s)
    except:
        make_success = False
    return make_success


def lift_target(docker_image, lift_command, target_dir, target, timeout_s):
    return make_target(
        docker_image,
        ["LIFT_COMMAND=" + lift_command, os.path.join(target_dir, target)],
        timeout_s,
    )


def smoke_test_target(docker_image, target_dir, target, timeout_s):
    return make_target(docker_image, [os.path.join(target_dir, target)], timeout_s)


def lift_and_test_targets(docker_image, lift_command, target_dir, targets, timeout_s):
    for target in targets:
        target_out = target.replace(".elf", LIFT_OUTPUT_EXT)
        if lift_target(docker_image, lift_command, target_dir, target_out, timeout_s):
            test_target = target.replace(".elf", TEST_OUTPUT_EXT)
            smoke_test_target(
                LIFTER_EVAL_DOCKER_IMAGE, target_dir, test_target, timeout_s
            )


def generate_report(opts, spec):
    results.stat(opts.subject, opts.target_ext, spec)


def collect_results_opts(main_args):
    arg_list = [LIFT_OUTPUT_EXT, TEST_OUTPUT_EXT]
    arg_list.append("--isa")
    for isa_entry in main_args.isa:
        arg_list.append(isa_entry.value)
    arg_list.append("--os")
    for os_entry in main_args.os:
        arg_list.append(os_entry.value)
    arg_list.append("--compiler")
    for cmplr in main_args.cplr:
        arg_list.append(cmplr.value)
    arg_list.append("--optimize")
    for opt in main_args.opt:
        arg_list.append(opt.value)

    opts = results.parse_cmd_line(arg_list)
    spec = CollectionSpec(
        opts.isa,
        opts.os,
        opts.compiler,
        opts.pie,
        opts.optimize,
        opts.obfuscate,
        opts.strip,
    )
    return opts, spec


def main():
    parser = argparse.ArgumentParser(
        description="Test a generic lifter against a list of subject binaries"
    )
    parser.add_argument(
        "-i",
        dest="docker_image",
        action="store",
        required=True,
        help="docker image to use for running the lifter",
    )
    parser.add_argument(
        "-l",
        dest="lift_command",
        action="store",
        required=True,
        help="command used to invoke the lifter (to be called in the format: `lift_command input_elf output_elf`)",
    )
    parser.add_argument(
        "-d",
        dest="target_directory",
        action="store",
        required=False,
        help="path to the subject binaries",
        default=DEFAULT_TARGET_DIR,
    )
    parser.add_argument(
        "-c",
        dest="clean",
        action="store_true",
        required=False,
        help="clean test artifacts before running",
    )
    parser.add_argument(
        "--isa", type=ISA, nargs="+", default=[], required=True, help=enum_help(ISA)
    )
    parser.add_argument(
        "--os", type=OS, nargs="+", default=[], required=True, help=enum_help(OS)
    )
    parser.add_argument(
        "--cplr",
        type=Compiler,
        nargs="+",
        default=[],
        required=True,
        help=enum_help(Compiler),
    )
    parser.add_argument(
        "--opt",
        type=Optimization,
        nargs="+",
        default=[],
        required=True,
        help=enum_help(Optimization),
    )
    parser.add_argument(
        "--timeout",
        type=int,
        action="store",
        required=False,
        help="Lift timeout in seconds",
        default=DEFAULT_TIMEOUT_S,
    )
    args = parser.parse_args()
    results_opts, results_spec = collect_results_opts(args)

    if args.clean:
        clean_test_artifacts(args.target_directory)
    targets = compile_target_list(results_opts.subject, results_spec)
    lift_and_test_targets(
        args.docker_image,
        args.lift_command,
        args.target_directory,
        targets,
        args.timeout,
    )
    generate_report(results_opts, results_spec)
    print("Lifter Eval Done!")


try:
    main()
except Exception as ex:
    print(
        "%slifter test failed with exception: %s%s"
        % (FAIL_COLOR, str(ex), DEFAULT_COLOR)
    )
    exit(1)
