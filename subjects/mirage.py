#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import DockerImage, OcamlDockerImage
from lifter_eval.subject import OcamlSubjectProperties, SmokeTestWithGrepMixin


class Properties(OcamlSubjectProperties, SmokeTestWithGrepMixin):
    name = "mirage"
    smoke_args = ["--help"]
    grep_pattern = "mirage"


#   @property
#   def building_image(self) -> DockerImage:
#       return MirageDockerImage(self.name, self.env.traits())


# class MirageDockerImage(OcamlDockerImage):
#        apt_packages = []

if __name__ == "__main__":
    parse_subject_args(Properties)
