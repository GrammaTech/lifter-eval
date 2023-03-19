#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import DockerImage, OcamlDockerImage
from lifter_eval.subject import OcamlSubjectProperties, SmokeTestWithGrepMixin


class Properties(OcamlSubjectProperties, SmokeTestWithGrepMixin):
    name = "magic-trace"
    smoke_args = ["--help"]
    grep_pattern = "Frama-C"

    @property
    def building_image(self) -> DockerImage:
        return MagicTraceDockerImage(self.name, self.env.traits())


class MagicTraceDockerImage(OcamlDockerImage):
    apt_packages = OcamlDockerImage.apt_packages + ["pkg-config"]


if __name__ == "__main__":
    parse_subject_args(Properties)
