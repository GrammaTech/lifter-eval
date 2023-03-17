#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties
from lifter_eval.docker import DockerImage, HaskellDockerImage


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "shellcheck"
    smoke_args = ["--version"]
    grep_pattern = "ShellCheck"

    @property
    def building_image(self) -> DockerImage:
        return ShellcheckDockerImage(self.name, self.env.traits())


class ShellcheckDockerImage(HaskellDockerImage):
    base_image = "haskell:8.10.7"


if __name__ == "__main__":
    parse_subject_args(Properties)
