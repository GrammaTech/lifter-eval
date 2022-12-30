#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepPropertiesMixin, SubjectProperties


class Properties(SubjectProperties, SmokeTestWithGrepPropertiesMixin):
    name = "hello"
    binary_path_in_repo = Path("hello")
    grep_pattern = "Hello World!"

    @property
    def build(self) -> str:
        cflags = self.env.cflags_var()
        ldflags = self.env.ldflags_var()
        return f"""\
cd {self.repo_dir.as_posix()}
{self.env.cc_var()} {cflags} {ldflags} -o {self.binary_path.as_posix()} hello.c
"""


if __name__ == "__main__":
    parse_subject_args(Properties)
