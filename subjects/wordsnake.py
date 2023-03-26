#!/usr/bin/env python3
from shlex import quote
from typing import List
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import FortranSubjectProperties, SmokeTestWithGrepMixin


class Properties(FortranSubjectProperties, SmokeTestWithGrepMixin):
    name = "wordsnake"
    smoke_stdin = "wordsnake_input.txt"
    grep_pattern = "WORDSNAKE"

    @property
    def evaluate(self) -> str:
        binary = self.binary_path.as_posix()
        # cannot "diff wordsnake_output.txt" because the result are non-deterministic
        return f"{binary} <<< {quote(self.smoke_stdin)} | grep -q 'Total number of characters =      254' -"


if __name__ == "__main__":
    parse_subject_args(Properties)
