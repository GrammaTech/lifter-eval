from abc import abstractmethod, ABC
import argparse
import itertools
import shutil
import shlex
import subprocess
import sys
from typing import List

class Handler(ABC):
    @abstractmethod
    def compile(self):
        ...

    @abstractmethod
    def binaries(self) -> List[str]:
        ...

    @abstractmethod
    def evaluate(self):
        ...

def main(handler: Handler):
    def compile(args):
        handler.compile()
        shutil.copy(handler.binaries()[0], args.output)

    def binaries(args):
        print("\n".join(handler.binaries()))

    def evaluate(args):
        shutil.copy(args.input, handler.binaries()[0])
        handler.evaluate()

    parser = argparse.ArgumentParser(
        description="Driver script supporting the following actions:")
    subparsers = parser.add_subparsers(
        dest="action", required=True, help="specify one of these actions")

    compile_parser = subparsers.add_parser("compile")
    compile_parser.set_defaults(func=compile)
    compile_parser.add_argument("output", help="resulting binary path")
    
    subparsers.add_parser("binaries").set_defaults(func=binaries)
    
    evaluate_parser = subparsers.add_parser("evaluate")
    evaluate_parser.add_argument("input", help="input binary path")
    evaluate_parser.set_defaults(func=evaluate)

    args = parser.parse_args()
    args.func(args)

def run_cmd(cmd, cwd=None, env=None, capture_stdout=False):
    print(" ".join(map(shlex.quote, cmd)))
    sys.stdout.flush()

    f = subprocess.check_output if capture_stdout else subprocess.check_call
    return f(cmd, cwd=cwd, env=env)

def as_bash_args(cmds):
    return ["bash", "-x", "-c", " && ".join(cmds)]

class ContainerScope:
    def __init__(
            self,
            image,
            cmd: List[str]=None, cwd=None, env: dict=None,
            volumes: dict=None
            ):
        args = ["docker", "create"]
        if cwd:
            args += ["-w", cwd]
        if env:
            args.extend(itertools.chain(*(
                ["-e", f"{k}={v}"] for k, v in env.items())))
        if volumes:
            args.extend(itertools.chain(*(
                ["-v", f"{k}:{v}"] for k, v in volumes.items())))
        args += [image]
        if cmd:
            args += cmd
        self.__args = args
        self.__container_id = None

    def __enter__(self, *_):
        self.__container_id = run_cmd(
            self.__args, capture_stdout=True).decode().strip()
        return self

    def __exit__(self, *_):
        run_cmd(["docker", "rm", "-f", self.__container_id])

    def copy_from_host(self, host_path, container_path):
        run_cmd(["docker", "cp", host_path,
                                 f"{self.__container_id}:{container_path}"])

    def copy_to_host(self, container_path, host_path):
        run_cmd(["docker", "cp", f"{self.__container_id}:{container_path}",
                                 host_path])

    def start(self):
        run_cmd(["docker", "start", "-a", self.__container_id])

    def commit(self, image):
        run_cmd(["docker", "commit", self.__container_id, image])
