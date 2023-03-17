#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties
from lifter_eval.docker import DockerImage, HaskellDockerImage


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "pandoc"
    smoke_args = ["--version"]
    grep_pattern = "pandoc"

    @property
    def building_image(self) -> DockerImage:
        return PandocDockerImage(self.name, self.env.traits())


class PandocDockerImage(HaskellDockerImage):
    base_image = "haskell:9.0.2"


if __name__ == "__main__":
    parse_subject_args(Properties)
