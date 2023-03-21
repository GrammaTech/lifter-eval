#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import OcamlDockerImage
from lifter_eval.subject import OcamlSubjectProperties, SmokeTestWithGrepMixin


class DockerImageImpl(OcamlDockerImage):
    apt_packages = OcamlDockerImage.apt_packages + [
        "libcairo2-dev",
        "libexpat1-dev",
        "libgtk-3-dev",
        "pkg-config",
    ]


class Properties(OcamlSubjectProperties, SmokeTestWithGrepMixin):
    name = "unison"
    smoke_args = ["-version"]
    grep_pattern = "unison"

    @property
    def building_image(self) -> DockerImageImpl:
        return DockerImageImpl(self.name, self.env.traits())


if __name__ == "__main__":
    parse_subject_args(Properties)
