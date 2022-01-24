from genericpath import exists
import os
import sys
import subprocess
import argparse

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
LIFTER_EVAL_DIR = os.path.abspath(SCRIPT_DIR + "/..")

# Import bin scripts
sys.path.insert(1, LIFTER_EVAL_DIR + "/bin")
import results
from alternate_make import (collect_targets, Compiler, binary_name, ISA, Optimization, enum_help, OS)

FAIL_COLOR = '\033[91m'
DEFAULT_COLOR = '\033[0m'

LIFTER_EVAL_ROOT = "/lifter-eval"
DEFAULT_TARGET_DIR = "results"
SUBJECT_DIR = "subjects"
DEFAULT_DOCKER_ARGS = ["docker",
                       "run",
                       "--rm",
                       "-it",
                       "-w",
                       LIFTER_EVAL_ROOT,
                       "-v",
                       LIFTER_EVAL_DIR + ":" + LIFTER_EVAL_ROOT]
LIFTER_EVAL_DOCKER_IMAGE = "registry.gitlab.com/grammatech/lifter-eval/build"
LIFT_OUTPUT_EXT = ".generic.rewritten"
FAIL_RECORD_EXT = ".failed"
TEST_OUTPUT_EXT = LIFT_OUTPUT_EXT + ".errno"

def clean_test_artifacts(target_dir):
    for file in os.listdir(target_dir):
        if file.endswith((LIFT_OUTPUT_EXT, FAIL_RECORD_EXT, TEST_OUTPUT_EXT)):
            os.remove(os.path.join(target_dir, file))

def compile_target_list(isa_list, os_list, compiler_list, flags=Optimization):
    targets = collect_targets(isa_list, os_list, compilers=compiler_list, flags=flags)[0]
    output = []
    for target in targets:
        target = binary_name(target).strip()
        # Test both stripped and non-stripped versions
        output.append(target.replace(".elf", ".nostrip.elf"))
        output.append(target.replace(".elf", ".strip.elf"))
    return output

def lift_target(docker_image, lift_command, target_dir, target_out):
    lifter_args = DEFAULT_DOCKER_ARGS.copy()
    lifter_args.extend([docker_image,
                        "make",
                        "LIFT_COMMAND=" + lift_command,
                        "-k",
                        os.path.join(target_dir, target_out)])
    return subprocess.call(lifter_args) == 0

def smoke_test_target(docker_image, target_dir, target):
    smoke_test_args = DEFAULT_DOCKER_ARGS.copy()
    smoke_test_args.extend([docker_image,
                            "make",
                            "-k",
                            os.path.join(target_dir, target)])
    subprocess.call(smoke_test_args)

def lift_and_test_targets(docker_image, lift_command, target_dir, targets):
    for target in targets:
        target_out = target.replace(".elf", LIFT_OUTPUT_EXT)
        if lift_target(docker_image, lift_command, target_dir, target_out):
            test_target = target.replace(".elf", TEST_OUTPUT_EXT)
            smoke_test_target(LIFTER_EVAL_DOCKER_IMAGE, target_dir, test_target)

def generate_report(isa_list, os_list):
    args = ['bin/results.py', LIFT_OUTPUT_EXT, TEST_OUTPUT_EXT]
    args.append("--isa")
    for isa_entry in isa_list:
        args.append(isa_entry.value)
    args.append("--os")
    for os_entry in os_list:
        args.append(os_entry.value)
    opts = results.parse_cmd_line(args)
    results.stat(opts.target_ext, opts)

def main():
    parser = argparse.ArgumentParser(description='Test a generic lifter against a list of subject binaries')
    parser.add_argument('-i', dest='docker_image', action='store', required=True,
                        help='docker image to use for running the lifter')
    parser.add_argument('-l', dest='lift_command', action='store', required=True,
                        help='command used to invoke the lifter (to be called in the format: `lift_command input_elf output_elf`)')
    parser.add_argument('-d', dest='target_directory', action='store', required=False,
                        help='path to the subject binaries', default=DEFAULT_TARGET_DIR)
    parser.add_argument('-c', dest='clean', action='store_true', required=False,
                        help='clean test artifacts before running')
    parser.add_argument("--isa", type=ISA, nargs="+", default=[], required=True,
                        help=enum_help(ISA))
    parser.add_argument("--os", type=OS, nargs="+", default=[], required=True,
                        help=enum_help(OS))
    parser.add_argument("--cplr", type=Compiler, nargs="+", default=[], required=True,
                        help=enum_help(Compiler))
    parser.add_argument("--opt", type=Optimization, nargs="+", default=[], required=True,
                        help=enum_help(Optimization))
    args = parser.parse_args()

    if args.clean:
        clean_test_artifacts(args.target_directory)
    targets = compile_target_list(args.isa, args.os, args.cplr, args.opt)
    lift_and_test_targets(args.docker_image, args.lift_command, args.target_directory, targets)
    generate_report(args.isa, args.os)
    print("Lifter Eval Done!")

try:
    main()
except Exception as ex:
    print("%slifter test failed with exception: %s%s" %\
        (FAIL_COLOR, str(ex), DEFAULT_COLOR))
    exit(1)
