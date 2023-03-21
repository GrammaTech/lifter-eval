#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, GoSubjectProperties
from pathlib import Path


class Properties(GoSubjectProperties, SmokeTestWithGrepMixin):
    name = "compose"
    binary_path_in_repo = Path("bin") / "build" / "docker-compose"
    smoke_args = ["--help"]
    grep_pattern = "docker compose"


if __name__ == "__main__":
    parse_subject_args(Properties)
