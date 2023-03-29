#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, OcamlProperties


class Properties(OcamlProperties, SmokeTestWithGrepMixin):
    name = "dune"
    smoke_args = ["--help"]
    grep_pattern = "OCaml"


if __name__ == "__main__":
    parse_subject_args(Properties)
