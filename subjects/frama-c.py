#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties

from lifter_eval.docker import DockerImage, OcamlDockerImage

class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "frama-c"
    build_dir = Path("build")
    smoke_args = ['-h']
    binary_path_in_repo = build_dir/ "bin/frama-c"
    grep_pattern = "Frama-C"

    @property
    def building_image(self) -> DockerImage:
        return FramaCDockerImage(self.name, self.env.traits())

    @property
    def build(self) -> str:
        cmd_str = f"cd {self.repo_dir.as_posix()}\n"
        cmd_str += "mkdir -p build\n"
        cmd_str += f"opam install -y --debug --destdir {self.build_dir} {self.name}\n"
        return cmd_str

class FramaCDockerImage(OcamlDockerImage):
        apt_packages = ["libgtksourceview-3.0-dev"]

if __name__ == "__main__":
    parse_subject_args(Properties)

