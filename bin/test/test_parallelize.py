import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parallelize import ProcessPool

def test():
    exit_codes = []
    def check_exit_code(expected_exit_code):
        def check(exit_code):
            assert exit_code == expected_exit_code
            exit_codes.append(exit_code)
        return check
        
    pool = ProcessPool(3)
    proc_num = 10
    for i in range(proc_num):
        pool.add([sys.executable, __file__, str(i)], check_exit_code(i))
    pool.wait()
    assert len(exit_codes) == proc_num

if __name__ == "__main__":
    code = int(sys.argv[1])
    print(f"{code}: stdout", flush=True)
    print(f"{code}: stderr", flush=True, file=sys.stderr)    
    time.sleep(1)
    sys.exit(code)