#!/usr/bin/env python3
from typing import List
from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import DockerImage, GoDockerImage
from lifter_eval.subject import (
    SmokeTestWithGrepMixin,
    SubjectProperties,
)
from pathlib import Path


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "osv-scanner"
    build_dir = Path('')
    binary_path_in_repo = build_dir / "osv-scanner"
    smoke_args = ["--help"]
    grep_pattern = "osv-scanner"

    @property
    def building_image(self) -> DockerImage:
        return OsvScannerDockerImage(self.name, self.env.traits())

    @property
    def build(self) -> str:
        cmd_str = "export PATH=$PATH:/usr/local/go/bin\n"
        cmd_str += "go mod tidy\n"
        # no Makefile for osv-scanner
        cmd_str += "go build ./cmd/osv-scanner/\n"

        return cmd_str


class OsvScannerDockerImage(GoDockerImage):
    apt_packages = [ ]


if __name__ == "__main__":
    parse_subject_args(Properties)



