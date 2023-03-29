#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import FortranProperties, SmokeTestWithGrepMixin


class Properties(FortranProperties, SmokeTestWithGrepMixin):
    name = "dijkstra"
    grep_pattern = "DIJKSTRA"

    @property
    def evaluate(self) -> str:
        return f"{self.binary_path.as_posix()} | diff dijkstra_output.txt -"


if __name__ == "__main__":
    parse_subject_args(Properties)
