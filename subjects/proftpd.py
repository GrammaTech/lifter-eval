#!/usr/bin/env python3
from pathlib import Path
from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import SubjectDockerImage
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties


class DockerImageImpl(SubjectDockerImage):
    apt_packages = [
        "libidn11-dev",
        "libnet-telnet-perl",
        "libtest-unit-perl",
        "libwww-perl",
    ]


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "proftpd"
    binary_path_in_repo = Path("proftpd")
    smoke_args = ["--version"]
    grep_pattern = "ProFTPD"

    @property
    def building_image(self) -> DockerImageImpl:
        return DockerImageImpl(self.name, self.env.traits())

    @property
    def build(self) -> str:
        return f"""\
./configure
make
"""

    @property
    def evaluate(self) -> str:
        tests_dir = self.repo_dir / "tests"
        test_cases = self.env.sandbox_path(Path("proftpd.tests.txt"))
        return f"""\
cd {tests_dir.as_posix()}
perl tests.pl $(cat {test_cases.as_posix()})\
"""


if __name__ == "__main__":
    parse_subject_args(Properties)
