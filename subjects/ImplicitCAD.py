#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "ImplicitCAD"
    binary_name = "extopenscad"
    smoke_args = ["-h"]
    grep_pattern = "extopenscad"


if __name__ == "__main__":
    parse_subject_args(Properties)
