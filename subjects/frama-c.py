#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties

from lifter_eval.docker import DockerImage, OcamlDockerImage

class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "frama-C"
    build_dir = Path("build")
    binary_path_in_repo = build_dir/ "frama-C"
    grep_pattern = ""

    @property
    def building_image(self) -> DockerImage:
        return FramaCDockerImage(self.name, self.env.traits())

    @property
    def build(self) -> str:
        cmd_str = f"cd {self.repo_dir.as_posix()}\n"
        cmd_str += "mkdir -p build\n"
        cmd_str += f"opam install -y --destdir {self.build_dir} {self.name}\n"
        return cmd_str

class FramaCDockerImage(OcamlDockerImage):
        apt_packages = []

if __name__ == "__main__":
    parse_subject_args(Properties)

