#!/usr/bin/env python3
from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SmokeTestWithGrepMixin, OcamlSubjectProperties
from lifter_eval.docker import OcamlDockerImage


class DockerImageImpl(OcamlDockerImage):
    base_image = "ocaml/opam:ubuntu-ocaml-4.14"
    apt_packages = OcamlDockerImage.apt_packages + [
        "autoconf",
        "graphviz",
        "libgmp-dev",
        "libgtksourceview-3.0-dev",
    ]


class Properties(OcamlSubjectProperties, SmokeTestWithGrepMixin):
    name = "frama-c"
    smoke_args = ["-h"]
    grep_pattern = "Frama-C"

    @property
    def building_image(self) -> DockerImageImpl:
        return DockerImageImpl(self.name, self.env.traits())


if __name__ == "__main__":
    parse_subject_args(Properties)
