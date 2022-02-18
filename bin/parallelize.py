import subprocess
import sys
import tempfile
from typing import Any, Callable, List, Tuple
import shutil

class ProcessPool:
    def __init__(self, max):
        self.__max = max
        self.__processes: List[Tuple[subprocess.Popen,Any,Callable[[int]]]] = []
        self.__stdout_captured = False

    def add(self, cmd, handle_exit_code):
        if len(self.__processes) == self.__max:
            self.__wait_for_any_process()

        stdout = None
        if self.__stdout_captured:
            stdout = tempfile.TemporaryFile()
        proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=stdout, stderr=stdout)
        proc.stdin.close()
        if stdout is None:
            self.__stdout_captured = True
        self.__processes.append((proc, stdout, handle_exit_code))

    def wait(self):
        while len(self.__processes):
            self.__wait_for_any_process()

    def __wait_for_any_process(self):
        while True:
            i = 0
            while i < len(self.__processes):
                p, stdout, handler = self.__processes[i]
                exit_code = p.poll()
                if exit_code is None and i == len(self.__processes) - 1:
                    # wait a little bit avoiding CPU consumption
                    try:
                        exit_code = p.wait(0.1)
                    except subprocess.TimeoutExpired:
                        pass
                 
                if exit_code is None:
                    i += 1
                else:
                    del self.__processes[i]
                    if stdout is None:
                        self.__stdout_captured = False
                    else:
                        _move_to_stdout(stdout)
                    handler(exit_code)
                    return

def _move_to_stdout(fo):
    try:
        fo.seek(0)
        shutil.copyfileobj(fo, sys.stdout.buffer)
        sys.stdout.flush()
    finally:
        fo.close()