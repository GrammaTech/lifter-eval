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
    name = "crowdsec"
    build_dir = Path('cmd')
    binary_path_in_repo = build_dir / "crowdsec/crowdsec"
    smoke_args = ["--help"]
    grep_pattern = "crowdsec"

    @property
    def building_image(self) -> DockerImage:
        return CrowdsecDockerImage(self.name, self.env.traits())

    @property
    def build(self) -> str:
        cmd_str = "export PATH=$PATH:/usr/local/go/bin\n"
        cmd_str += "go mod tidy\n"
        cmd_str += "make\n"

        return cmd_str


class CrowdsecDockerImage(GoDockerImage):
    apt_packages = [ ]


if __name__ == "__main__":
    parse_subject_args(Properties)


