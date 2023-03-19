#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties

from lifter_eval.docker import DockerImage, HaskellDockerImage


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "kmonad"
    smoke_args = ["--version"]
    grep_pattern = "kmonad"

    @property
    def building_image(self) -> DockerImage:
        return KmonadDockerImage(self.name, self.env.traits())


class KmonadDockerImage(HaskellDockerImage):
    base_image = "haskell:9.2.5"


if __name__ == "__main__":
    parse_subject_args(Properties)
