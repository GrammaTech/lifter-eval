#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, GoSubjectProperties
from pathlib import Path


class Properties(GoSubjectProperties, SmokeTestWithGrepMixin):
    name = "nsq"
    binary_path_in_repo = Path("build") / "nsqd"
    smoke_args = ["-version"]
    grep_pattern = "nsqd"


if __name__ == "__main__":
    parse_subject_args(Properties)
