#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import FortranSubjectProperties, SmokeTestWithGrepMixin


class Properties(FortranSubjectProperties, SmokeTestWithGrepMixin):
    name = "satisfy"
    grep_pattern = "SATISFY"

    @property
    def evaluate(self) -> str:
        return f"{self.binary_path.as_posix()} | diff satisfy_output.txt -"


if __name__ == "__main__":
    parse_subject_args(Properties)
