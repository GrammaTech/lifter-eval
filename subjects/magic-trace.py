#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import OcamlDockerImage
from lifter_eval.subject import OcamlSubjectProperties, SmokeTestWithGrepMixin


class DockerImageImpl(OcamlDockerImage):
    apt_packages = OcamlDockerImage.apt_packages + ["pkg-config"]


class Properties(OcamlSubjectProperties, SmokeTestWithGrepMixin):
    name = "magic-trace"
    smoke_args = ["--help"]
    grep_pattern = "magic-trace"

    @property
    def building_image(self) -> DockerImageImpl:
        return DockerImageImpl(self.name, self.env.traits())


if __name__ == "__main__":
    parse_subject_args(Properties)
