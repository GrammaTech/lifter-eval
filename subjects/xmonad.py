#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, HaskellSubjectProperties
from lifter_eval.docker import DockerImage, HaskellDockerImage


class Properties(HaskellSubjectProperties, SmokeTestWithGrepMixin):
    name = "xmonad"
    smoke_args = ["--version"]
    grep_pattern = "xmonad"

    @property
    def building_image(self) -> DockerImage:
        return XmonadDockerImage(self.name, self.env.traits())


class XmonadDockerImage(HaskellDockerImage):
    apt_packages = HaskellDockerImage.apt_packages + [
        "libxss1",
        "libxss-dev",
        "libxrandr-dev",
    ]


if __name__ == "__main__":
    parse_subject_args(Properties)
