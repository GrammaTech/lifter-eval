#!/usr/bin/env python3
from shlex import quote
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "dijkstra"
    grep_pattern = "DIJKSTRA"

    @property
    def build(self):
        compiler = self.traits.compiler.value
        flags = " ".join(map(quote, self.cflags + self.ldflags))
        return f"{compiler} -o {self.binary_name} {flags} dijkstra.f90"

    @property
    def evaluate(self) -> str:
        return f"{self.binary_path.as_posix()} | diff dijkstra_output.txt -"


if __name__ == "__main__":
    parse_subject_args(Properties)
