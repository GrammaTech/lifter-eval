#!/usr/bin/env python3
from shlex import quote
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "dijkstra_openmp"
    grep_pattern = "DIJKSTRA"

    @property
    def build(self):
        compiler = self.traits.compiler.value
        flags = " ".join(map(quote, self.cflags + self.ldflags))
        return f"{compiler} -fopenmp -o {self.binary_name} {flags} dijkstra_openmp.f90"

    @property
    def smoke_test(self) -> str:
        return "OMP_NUM_THREADS=1 " + super().smoke_test

    @property
    def evaluate(self) -> str:
        binary = self.binary_path.as_posix()
        case1 = f"OMP_NUM_THREADS=1 {binary} | diff dijkstra_openmp_output.txt -"
        mt_cases = [
            f"OMP_NUM_THREADS={n} {binary} | grep -q 'Normal end of execution'"
            for n in range(2, 4 + 1)
        ]
        return "\n".join(["set -e"] + [case1] + mt_cases)


if __name__ == "__main__":
    parse_subject_args(Properties)
