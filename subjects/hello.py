#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "hello"
    binary_path_in_repo = Path("hello")
    grep_pattern = "Hello World!"

    @property
    def build(self) -> str:
        cflags = " ".join(self.cflags)
        ldflags = " ".join(self.ldflags)
        return f"""\
{self.cc} {cflags} {ldflags} -o {self.binary_path.as_posix()} hello.c
"""


if __name__ == "__main__":
    parse_subject_args(Properties)
