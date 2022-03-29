from dataclasses import dataclass
import shlex
import subprocess
import sys
import tempfile
from typing import IO, Any, Callable, Iterable, List, Optional, Tuple, cast
import shutil

def print_cmd(cmd):
    print(" ".join(map(shlex.quote, cmd)), flush=True)

@dataclass
class Task:
    cmd: List[str]
    handle_exit_code: Callable[[int], None]

class ProcessScheduler:
    def __init__(self, max):
        self.__max = max
        self.__processes: List[Tuple[subprocess.Popen,Any,Callable[[int]]]] = []
        self.__stdout_captured = False

    def add(self, task: Task):
        if len(self.__processes) == self.__max:
            self.wait_for_any_process()

        stdout = None
        if self.__stdout_captured:
            stdout = tempfile.TemporaryFile()
        print_cmd(task.cmd)
        proc = subprocess.Popen(
            task.cmd, stdin=subprocess.PIPE, stdout=stdout, stderr=stdout)
        cast(IO[bytes], proc.stdin).close()
        if stdout is None:
            self.__stdout_captured = True
        self.__processes.append((proc, stdout, task.handle_exit_code))

    def wait(self):
        while len(self.__processes):
            self.wait_for_any_process()

    def wait_for_any_process(self):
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

class TaskGroup:
    def __init__(self, tasks: Iterable[Task]):
        self.__tasks = list(tasks)

    def tasks(self):
        return self.__tasks
    
    def empty(self):
        return len(self.__tasks) == 0

    def pop_next(self) -> Optional[Task]:
        assert not self.empty()
        return self.__tasks.pop(0)

class ExclusiveTaskGroup(TaskGroup):
    def __init__(self, tasks: Iterable[Task]):
        super().__init__(tasks)
        self.__exclusive = False

    def pop_next(self) -> Optional[Task]:
        if self.__exclusive:
            return None

        task = cast(Task, super().pop_next())
        
        def handle_exit_code(exit_code: int):
            self.__exclusive = False
            task.handle_exit_code(exit_code)

        self.__exclusive = True
        return Task(task.cmd, handle_exit_code)

def run_groups(groups_iter: Iterable[TaskGroup], scheduler: ProcessScheduler):
    groups = list(filter(lambda g: not g.empty(), groups_iter))
    
    while groups:
        new_task_scheduled = False
        i = 0
        while i < len(groups):
            tasks = groups[i]
            task = tasks.pop_next()
            if task:
                scheduler.add(task)
                new_task_scheduled = True
            
            if tasks.empty():
                del groups[i]
            else:
                i += 1
        
        if not new_task_scheduled:
            scheduler.wait_for_any_process()
    scheduler.wait()
