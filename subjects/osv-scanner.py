#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, GoSubjectProperties
from pathlib import Path


class Properties(GoSubjectProperties, SmokeTestWithGrepMixin):
    name = "osv-scanner"
    binary_path_in_repo = Path("osv-scanner")
    smoke_args = ["--help"]
    grep_pattern = "osv-scanner"
    build = "go mod tidy && go build ./cmd/osv-scanner/"


if __name__ == "__main__":
    parse_subject_args(Properties)
