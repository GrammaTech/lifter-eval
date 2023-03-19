#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "shellcheck"
    smoke_args = ["--version"]
    grep_pattern = "ShellCheck"

if __name__ == "__main__":
    parse_subject_args(Properties)
