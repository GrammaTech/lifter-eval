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
    name = "cli"
    build_dir = Path('bin')
    binary_path_in_repo = build_dir / "gh"
    smoke_args = [""]
    grep_pattern = "GitHub"

    @property
    def building_image(self) -> DockerImage:
        return CliDockerImage(self.name, self.env.traits())

    @property
    def build(self) -> str:
        #cflags = self.env.cflags_var().split(" ")
        #opt_flag = 0
        #for flag in cflags:
        #    if flag == '-O0':
        #        opt_flag = "-gcflags -N"

        #cmd_str = f"CFLAGS={quote(opt_flag)} "
        cmd_str = "export PATH=$PATH:/usr/local/go/bin\n"
        cmd_str += "go mod tidy\n"
        cmd_str += "make\n"

        return cmd_str


class CliDockerImage(GoDockerImage):
    apt_packages = [ ]


if __name__ == "__main__":
    parse_subject_args(Properties)

