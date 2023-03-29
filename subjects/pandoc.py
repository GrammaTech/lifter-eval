#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellProperties


class Properties(HaskellProperties, SmokeTestWithGrepMixin):
    name = "pandoc"
    smoke_args = ["--version"]
    grep_pattern = "pandoc"


if __name__ == "__main__":
    parse_subject_args(Properties)
