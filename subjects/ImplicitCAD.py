#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties

from lifter_eval.docker import DockerImage, HaskellDockerImage

class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "ImplicitCAD"
    build_dir = Path("bin")
    binary_path_in_repo = build_dir/ "extopenscad"
    smoke_args = ["-h"]
    grep_pattern = "extopenscad"

    @property
    def building_image(self) -> DockerImage:
        return ImplicitCADDockerImage(self.name.lower(), self.env.traits())

    @property
    def build(self) -> str:
        cflags = self.env.cflags_var().split(" ")
        flag_str = ""
        for flag in cflags:
            flag_str += f"--ghc-options {'-fPIE' if flag == '-fpie' else flag} "

        ldflags = self.env.ldflags_var()
        cmd_str = f"cd {self.repo_dir.as_posix()}\n"
        cmd_str += "mkdir -p bin\n"
        cmd_str += f"stack --allow-different-user --local-bin-path {self.build_dir} build --copy-bins {flag_str}\n"

        return cmd_str

class ImplicitCADDockerImage(HaskellDockerImage):
        apt_packages = []

if __name__ == "__main__":
    parse_subject_args(Properties)
