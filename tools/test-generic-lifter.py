from genericpath import exists
import os
import subprocess
import argparse

FAIL_COLOR = '\033[91m'
DEFAULT_COLOR = '\033[0m'

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
LIFTER_EVAL_DIR = os.path.abspath(SCRIPT_DIR + "/..")
LIFTER_EVAL_ROOT = "/lifter-eval"
DEFAULT_TARGET_DIR = LIFTER_EVAL_ROOT + "/results"

def compile_target_list(target_list_path):
    target_file = open(target_list_path)
    targets = target_file.readlines()
    target_file.close()
    output = []
    for target in targets:
        # Remove the platform tags
        target = target[target.index(".") + 1:len(target)]
        target = target[target.index(".") + 1:len(target)].strip()
        # Test both stripped and non-stripped versions
        output.append(target.replace(".elf", ".nostrip.elf"))
        output.append(target.replace(".elf", ".strip.elf"))
    return output

def lift_target(docker_image, lift_command, target_dir, target_in, target_out):
    fail_record_path = target_out + ".failed"
    if (exists(fail_record_path)):
        print("Fail record " + fail_record_path + " exists, skipping test.")
        return

    lifter_args = ["docker",
                    "run",
                    "--rm",
                    "-it",
                    "-w",
                    LIFTER_EVAL_ROOT,
                    "-v",
                    LIFTER_EVAL_DIR + ":" + LIFTER_EVAL_ROOT,
                    docker_image,
                    "bash",
                    lift_command,
                    target_dir + "/" + target_in,
                    target_dir + "/" + target_out]
    try:
        subprocess.check_call(lifter_args)
    except Exception as ex:
        # Record the failed lift
        fail_record = open(fail_record_path, "w")
        fail_record.write(str(ex))
        fail_record.close()

def lift_targets(docker_image, lift_command, target_dir, targets):
    for target in targets:
        target_out = target.replace(".elf", ".rewritten")
        lift_target(docker_image, lift_command, target_dir, target, target_out)

def smoke_test_results():
    pass

def generate_report():
    pass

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
    args = parser.parse_args()

    targets = compile_target_list(args.target_list)
    lift_targets(args.docker_image, args.lift_command, args.target_directory, targets)
    smoke_test_results()
    generate_report()

try:
    main()
except Exception as ex:
    print("%slifter test failed with exception: %s%s" %\
        (FAIL_COLOR, str(ex), DEFAULT_COLOR))
    exit(1)
