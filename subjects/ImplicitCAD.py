#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties

from lifter_eval.docker import DockerImage, HaskellDockerImage


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "ImplicitCAD"
    binary_name = "extopenscad"
    smoke_args = ["-h"]
    grep_pattern = "extopenscad"

    @property
    def building_image(self) -> DockerImage:
        return ImplicitCADDockerImage(self.name.lower(), self.env.traits())


class ImplicitCADDockerImage(HaskellDockerImage):
    base_image = "haskell:8.8.4"


if __name__ == "__main__":
    parse_subject_args(Properties)
