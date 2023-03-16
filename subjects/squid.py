#!/usr/bin/env python3
from pathlib import Path
from typing import List

from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import DockerImage, SubjectDockerImage
from lifter_eval.subject import (
    SmokeTestWithGrepMixin,
    SubjectProperties,
    shell_build_variables,
)


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "squid"
    build_subdir = Path("src")
    binary_path_in_repo = build_subdir / self.name
    test_repo_subdir = Path("squid_test")

    afl_fuzz = None
    grep_pattern = "pdftest"

    @property
    def building_image(self) -> DockerImage:
        return SquidDockerImage(self.name, self.env.traits())

    @property
    def git_submodules(self):
        return super().git_submodules + [self.test_repo_subdir]

    @property
    def build_dir(self) -> Path:
        return self.env.sandbox_path(self.repo_subdir / self.build_subdir)

    @property
    def build(self) -> str:
        git_cmds = f"git clean -dfx\ngit checkout -- .\ngit apply ../squid.patch\n"
        build_vars = shell_build_variables(self.env)
        flags = f"CXX={build_vars.compiler} CXXFLAGS=



        return f"""\
mkdir -p {self.build_dir.as_posix()}
cd {self.build_dir.as_posix()}
{shell_build_variables(self.env, exclude_pie=True)}\
    cmake -DTESTDATADIR={self.env.sandbox_path(self.test_repo_subdir).as_posix()}\
        -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON ..
make
"""

    @property
    def smoke_test_binary(self) -> Path:
        return self.build_dir / "test" / "perf-test"

    @property
    def evaluate(self) -> str:
        return f"cd {self.build_dir.as_posix()} && make test"

    @property
    def afl_args(self) -> str:
        return str(self.smoke_test_binary)


class SquidDockerImage(SubjectDockerImage):
    apt_packages = [
        "libboost-dev",
        "libcairo-dev",
        "liblcms2-dev",
        "libjpeg-dev",
        "libfontconfig-dev",
        "libfreetype6-dev",
        "libgtk-3-dev",
        "libopenjp2-7-dev",
        "libtiff-dev",
        "qt5-default",
    ]


if __name__ == "__main__":
    parse_subject_args(Properties)

