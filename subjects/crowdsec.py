#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, GoSubjectProperties
from pathlib import Path


class Properties(GoSubjectProperties, SmokeTestWithGrepMixin):
    name = "crowdsec"
    binary_path_in_repo = Path("cmd") / "crowdsec" / "crowdsec"
    smoke_args = ["--help"]
    grep_pattern = "crowdsec"
    grep_stderr = True


if __name__ == "__main__":
    parse_subject_args(Properties)
