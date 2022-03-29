import os
import sys
import time
from unittest.mock import Mock

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parallelize import (
    ExclusiveTaskGroup, ProcessScheduler, run_groups, Task, TaskGroup)

class TestExclusiveTaskGroup:
    def test_empty(self):
        empty = ExclusiveTaskGroup([])
        assert empty.empty()

    def test_non_empty(self):
        handle_exit_code = Mock()
        non_empty = ExclusiveTaskGroup([Task(["process"], handle_exit_code)])
        assert not non_empty.empty()

    def test_empty_after_popping_single_task(self):
        handle_exit_code = Mock()
        g = ExclusiveTaskGroup([Task(["process"], handle_exit_code)])
        task = g.pop_next()
        assert task
        assert g.empty()

    def test_next_task_available_only_after_first_one_is_done(self):
        first_exit_code = Mock()
        next_exit_code = Mock()
        g = ExclusiveTaskGroup([Task(["process1"], first_exit_code),
                                Task(["process2"], next_exit_code)])
        first_task = g.pop_next()
        assert first_task
        next_task = g.pop_next()
        assert next_task is None
        assert not g.empty()
        
        expected_exit_code = 123
        first_task.handle_exit_code(expected_exit_code)
        first_exit_code.assert_called_once_with(expected_exit_code)
        next_task = g.pop_next()
        assert next_task
        assert g.empty()

class TestRunExclusiveGroups:
    def test_same_group_tasks_do_not_run_in_parallel(self):
        scheduler = ProcessScheduler(3)
        handle_exit_code = Mock()
        task = Task(_one_second_cmd(), handle_exit_code)
        groups = [ExclusiveTaskGroup([task, task, task])]
        start = time.time()
        run_groups(groups, scheduler)
        
        # all three 1-second tasks should be run sequentially and take 3 seconds
        stop = time.time()
        assert stop - start < 3.7
        assert stop - start >= 3
        handle_exit_code.assert_called_with(0)
        assert handle_exit_code.call_count == 3

    def test_different_group_tasks_run_in_parallel(self):
        scheduler = ProcessScheduler(3)
        handle_exit_code = Mock()
        task = Task(_one_second_cmd(), handle_exit_code)
        groups = [ExclusiveTaskGroup([t]) for t in [task, task, task]]
        start = time.time()
        run_groups(groups, scheduler)
        
        # all three 1-second tasks should be run in parallel 
        # and take about 1 second to finish
        stop = time.time()
        assert stop - start < 1.5
        assert stop - start >= 1
        handle_exit_code.assert_called_with(0)
        assert handle_exit_code.call_count == 3

    def test_exclusive_and_non_exclusive_group_mixed(self):
        scheduler = ProcessScheduler(3)
        handle_exit_code = Mock()
        task = Task(_one_second_cmd(), handle_exit_code)
        two_tasks = [task, task]
        exclusive_group = ExclusiveTaskGroup(two_tasks)
        four_tasks = two_tasks + two_tasks
        non_exclusive_group = TaskGroup(four_tasks)
        start = time.time()
        run_groups([exclusive_group, non_exclusive_group], scheduler)
        
        # while 2 exclusive tasks should take at least 2 seconds 
        # to run sequentially, other 4 tasks should take at least 2 seconds
        # to run in parallel using 2 processes left
        stop = time.time()
        assert stop - start < 2.5
        assert stop - start >= 2 
        handle_exit_code.assert_called_with(0)
        assert handle_exit_code.call_count == 6

def test():
    exit_codes = []
    def check_exit_code(expected_exit_code):
        def check(exit_code):
            assert exit_code == expected_exit_code
            exit_codes.append(exit_code)
        return check
        
    scheduler = ProcessScheduler(3)
    proc_num = 10
    for i in range(proc_num):
        scheduler.add(Task(_one_second_cmd(i), check_exit_code(i)))
    scheduler.wait()
    assert len(exit_codes) == proc_num

def _one_second_cmd(exit_code: int=0):
    return [sys.executable, __file__, str(exit_code)]

if __name__ == "__main__":
    code = int(sys.argv[1])
    print(f"{code}: stdout", flush=True)
    print(f"{code}: stderr", flush=True, file=sys.stderr)    
    time.sleep(1)
    sys.exit(code)