from genericpath import exists
import os
import sys
import subprocess
import argparse
from threading import Thread

DEFAULT_TIMEOUT_S = 10 * 60
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
LIFTER_EVAL_DIR = os.path.abspath(SCRIPT_DIR + "/..")

# Import bin scripts
sys.path.insert(1, LIFTER_EVAL_DIR + "/bin")
import results
from alternate_make import (
    add_options_no_target,
    CollectionSpec,
    collect_targets,
    binary_name,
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


def compile_target_list(subjects, spec):
    targets = collect_targets(subjects, spec)[0]
    output = []
    for target in targets:
        output.append(binary_name(target))
    return output


def make_target(docker_image, make_args, timeout_s):
    lifter_args = DEFAULT_DOCKER_ARGS.copy()
    lifter_args.extend(["--env", f"GENERIC_TIMEOUT={timeout_s}s"])
    lifter_args.extend([docker_image, "make"])
    lifter_args.extend(make_args)
    return subprocess.call(lifter_args) == 0


def lift_target(docker_image, lift_command, target_dir, target, timeout_s):
    return make_target(
        docker_image,
        ["LIFT_COMMAND=" + lift_command, os.path.join(target_dir, target)],
        timeout_s,
    )


def smoke_test_target(docker_image, target_dir, target, timeout_s):
    return make_target(docker_image, [os.path.join(target_dir, target)], timeout_s)


def lift_and_test_target(docker_image, lift_command, target_dir, target, timeout_s):
    target_out = target.replace(".elf", LIFT_OUTPUT_EXT)
    if lift_target(docker_image, lift_command, target_dir, target_out, timeout_s):
        test_target = target.replace(".elf", TEST_OUTPUT_EXT)
        smoke_test_target(LIFTER_EVAL_DOCKER_IMAGE, target_dir, test_target, timeout_s)


def lift_and_test_targets(
    docker_image, lift_command, target_dir, targets, timeout_s, parallelize
):
    threads = []
    for target in targets:
        if parallelize:
            thread = Thread(
                target=lift_and_test_target,
                args=(docker_image, lift_command, target_dir, target, timeout_s),
            )
            thread.start()
            threads.append(thread)
        else:
            lift_and_test_target(
                docker_image, lift_command, target_dir, target, timeout_s
            )

    # Make sure all threads finish running before we exit
    for thread in threads:
        thread.join()


def generate_report(subjects, spec):
    results.stat(subjects, [LIFT_OUTPUT_EXT, TEST_OUTPUT_EXT], spec)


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
        "-p",
        dest="parallelize",
        action="store_true",
        required=False,
        help="Run subject tests in parallel (lift command must be parallelizable)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        action="store",
        required=False,
        help="Lift timeout in seconds",
        default=DEFAULT_TIMEOUT_S,
    )
    add_options_no_target(parser)

    args = parser.parse_args()
    results_spec = CollectionSpec(
        args.isa,
        args.os,
        args.compiler,
        args.pie,
        args.optimize,
        args.obfuscate,
        args.strip,
    )

    if args.clean:
        clean_test_artifacts(args.target_directory)
    targets = compile_target_list(args.subject, results_spec)
    lift_and_test_targets(
        args.docker_image,
        args.lift_command,
        args.target_directory,
        targets,
        args.timeout,
        args.parallelize,
    )
    generate_report(args.subject, results_spec)
    print("Lifter Eval Done!")


try:
    main()
except Exception as ex:
    print(
        "%slifter test failed with exception: %s%s"
        % (FAIL_COLOR, str(ex), DEFAULT_COLOR)
    )
    exit(1)
