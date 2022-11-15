import os
import sys
import argparse
import subprocess

DEFAULT_MAX_CONTAINERS = 1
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
from parallelize import ProcessScheduler, run_tasks, serial_tasks_from_commands

FAIL_COLOR = "\033[91m"
DEFAULT_COLOR = "\033[0m"

LIFTER_EVAL_ROOT = "/lifter-eval"
DEFAULT_TARGET_DIR = "results"
SUBJECT_DIR = "subjects"
DOCKER_CONTAINER_NAME = "generic-lifter-container"
DOCKER_HOST_CONTAINER_NAME = "generic-lifter-container-host"
DEFAULT_DOCKER_ARGS = [
    "docker",
    "exec",
    "-w",
    LIFTER_EVAL_ROOT,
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


def make_target_cmd(docker_name, make_args, timeout_s):
    lifter_args = DEFAULT_DOCKER_ARGS.copy()
    lifter_args.extend(
        [
            "--env",
            f"LIFTER_EVAL_GENERIC_TIMEOUT={timeout_s}s",
            docker_name,
            "make",
        ]
    )
    lifter_args.extend(make_args)
    return lifter_args


def stop_docker_container(container_name):
    try:
        subprocess.check_call(["docker", "rm", "-f", container_name])
    except:
        print(f"Warning: Failed to kill docker container {container_name}")


def stop_docker():
    stop_docker_container(DOCKER_CONTAINER_NAME)
    stop_docker_container(DOCKER_HOST_CONTAINER_NAME)


def start_docker_container(docker_image, container_name, hostname):
    lifter_args = [
        "docker",
        "run",
        "-dt",
        "-v",
        LIFTER_EVAL_DIR + ":" + LIFTER_EVAL_ROOT,
        "--name",
        container_name,
    ]
    if hostname:
        lifter_args.extend(["--network=host"])
        lifter_args.extend(["--hostname", hostname])
    lifter_args.append(docker_image)
    subprocess.check_call(lifter_args)


def start_docker(docker_image):
    # Make sure we aren't already running these docker containers
    stop_docker()
    start_docker_container(docker_image, DOCKER_CONTAINER_NAME, None)
    start_docker_container(docker_image, DOCKER_HOST_CONTAINER_NAME, "test.com")


def lift_target_cmd(lift_command, target_dir, target, timeout_s):
    lift_target = target.replace(".elf", LIFT_OUTPUT_EXT)
    return make_target_cmd(
        DOCKER_CONTAINER_NAME,
        ["LIFT_COMMAND=" + lift_command, os.path.join(target_dir, lift_target)],
        timeout_s,
    )


def smoke_test_target_cmd(target_dir, target, timeout_s):
    test_target = target.replace(".elf", TEST_OUTPUT_EXT)
    docker_name = (
        DOCKER_HOST_CONTAINER_NAME if "sendmail" in target else DOCKER_CONTAINER_NAME
    )
    return make_target_cmd(
        docker_name, [os.path.join(target_dir, test_target)], timeout_s
    )


def lift_and_test_targets(lift_command, target_dir, targets, timeout_s, max_containers):
    scheduler = ProcessScheduler(max_containers)
    tasks = []
    for target in targets:
        lift_task = lift_target_cmd(lift_command, target_dir, target, timeout_s)
        test_task = smoke_test_target_cmd(target_dir, target, timeout_s)
        tasks.extend(serial_tasks_from_commands([lift_task, test_task]))

    run_tasks(tasks, scheduler)


def generate_report(subjects, spec):
    results.stat(subjects, [LIFT_OUTPUT_EXT, TEST_OUTPUT_EXT], spec)


if __name__ == "__main__":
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
        "--timeout",
        type=int,
        action="store",
        required=False,
        help="Lift timeout in seconds",
        default=DEFAULT_TIMEOUT_S,
    )
    parser.add_argument(
        "--max-containers",
        type=int,
        metavar="N",
        help="run up to N docker containers in parallel",
        default=DEFAULT_MAX_CONTAINERS,
    )
    add_options_no_target(parser)
    args = parser.parse_args()
    start_docker(args.docker_image)
    ret_val = 0
    try:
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
            args.lift_command,
            args.target_directory,
            targets,
            args.timeout,
            args.max_containers,
        )
        generate_report(args.subject, results_spec)
        print("Lifter Eval Done!")
    except Exception as ex:
        print(
            "%slifter test failed with exception: %s%s"
            % (FAIL_COLOR, str(ex), DEFAULT_COLOR)
        )
        ret_val = 1
    finally:
        stop_docker()
    exit(ret_val)
