from genericpath import exists
import os
import sys
import subprocess
import argparse

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
LIFTER_EVAL_DIR = os.path.abspath(SCRIPT_DIR + "/..")

# Import the results script
sys.path.insert(1, LIFTER_EVAL_DIR + "/bin")
import results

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
LIFT_OUTPUT_EXT = ".rewritten"
FAIL_RECORD_EXT = ".failed"
TEST_OUTPUT_EXT = ".rewritten.errno"

def clean_test_artifacts(target_dir):
    for file in os.listdir(target_dir):
        if file.endswith((LIFT_OUTPUT_EXT, FAIL_RECORD_EXT, TEST_OUTPUT_EXT)):
            os.remove(os.path.join(target_dir, file))

def compile_target_list(target_list_path):
    target_file = open(target_list_path)
    targets = target_file.readlines()
    target_file.close()
    output = []
    for target in targets:
        target = target.strip()
        # Test both stripped and non-stripped versions
        output.append(target.replace(".elf", ".nostrip.elf"))
        output.append(target.replace(".elf", ".strip.elf"))
    return output

def lift_target(docker_image, lift_command, target_dir, target_in, target_out):
    fail_record_path = os.path.join(target_dir, target_out + ".failed")
    if (exists(fail_record_path)):
        print("Fail record " + fail_record_path + " exists, skipping lift.")
        return False

    lifter_args = DEFAULT_DOCKER_ARGS.copy()
    lifter_args.extend([docker_image,
                        "bash",
                        lift_command,
                        os.path.join(target_dir, target_in),
                        os.path.join(target_dir, target_out)])
    try:
        subprocess.check_call(lifter_args)
        return True
    except Exception as ex:
        print("recording failure to " + fail_record_path)
        # Record the failed lift
        fail_record = open(fail_record_path, "w")
        fail_record.write(str(ex))
        fail_record.close()
        return False

def smoke_test_target(docker_image, target_dir, target):
    errno = 0
    smoke_test_args = DEFAULT_DOCKER_ARGS.copy()
    smoke_test_args.extend([docker_image,
                            "make",
                            "-k",
                            os.path.join(target_dir, target)])
    try:
        subprocess.check_call(smoke_test_args)
    except subprocess.CalledProcessError as ex:
        errno = ex.returncode
    return errno == 0

def lift_and_test_targets(docker_image, lift_command, target_dir, targets):
    for target in targets:
        # Remove the platform tags
        target_in = target[target.index(".") + 1:len(target)]
        target_in = target_in[target_in.index(".") + 1:len(target_in)].strip()
        target_out = target.replace(".elf", LIFT_OUTPUT_EXT)
        if lift_target(docker_image, lift_command, target_dir, target_in, target_out):
            test_target = target.replace(".elf", TEST_OUTPUT_EXT)
            smoke_test_target(LIFTER_EVAL_DOCKER_IMAGE, target_dir, test_target)

def generate_report():
    sys.argv = ['bin/results.py', LIFT_OUTPUT_EXT, TEST_OUTPUT_EXT]
    opts = results.parse_cmd_line()
    results.stat(opts.target_ext, opts)

def main():
    parser = argparse.ArgumentParser(description='Test a generic lifter against a list of subject binaries')
    parser.add_argument('-t', dest='target_list', action='store', required=True,
                        help='path to a file containing a list of valid target binaries')
    parser.add_argument('-i', dest='docker_image', action='store', required=True,
                        help='docker image to use for running the lifter')
    parser.add_argument('-l', dest='lift_command', action='store', required=True,
                        help='command used to invoke the lifter (to be called in the format: `lift_command input_elf output_elf`)')
    parser.add_argument('-d', dest='target_directory', action='store', required=False,
                        help='path to the subject binaries', default=DEFAULT_TARGET_DIR)
    parser.add_argument('-c', dest='clean', action='store_true', required=False,
                        help='clean test artifacts before running')
    args = parser.parse_args()

    if args.clean:
        clean_test_artifacts(args.target_directory)
    targets = compile_target_list(args.target_list)
    lift_and_test_targets(args.docker_image, args.lift_command, args.target_directory, targets)
    generate_report()
    print("Lifter Eval Done!")

try:
    main()
except Exception as ex:
    print("%slifter test failed with exception: %s%s" %\
        (FAIL_COLOR, str(ex), DEFAULT_COLOR))
    exit(1)
