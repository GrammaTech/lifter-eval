#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties

class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "shellcheck"
    build_dir = Path("bin")
    binary_path_in_repo = build_dir/ "shellcheck"
    grep_pattern = "ShellCheck"

    @property
    def build(self) -> str:
        cflags = self.env.cflags_var().split(" ")
        flag_str = ""
        for flag in cflags:
            flag_str += f"--ghc-options {flag} "

        ldflags = self.env.ldflags_var()
        cmd_str = f"cd {self.repo_dir.as_posix()}\n"
        cmd_str += "mkdir bin\n"
        cmd_str += f"stack --local-bin-path {build_dir} build --copy-bins {flag_str}\n"

        return cmd_str

