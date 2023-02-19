#!/usr/bin/env python3
import os
from pathlib import Path
from typing import List

from lifter_eval.cli import parse_subject_args
from lifter_eval.docker import DockerImage, SubjectDockerImage
from lifter_eval.subject import SmokeTestWithGrepMixin, SubjectProperties
from lifter_eval.traits import ISA


class Properties(SubjectProperties, SmokeTestWithGrepMixin):
    name = "unrealircd"
    inst_dir = Path(
        "inst-path-long-enough-for-patchelf"
    )  # see also "./unrealircd.config.settings"
    binary_path_in_repo = inst_dir / "bin" / name
    test_repo_subdir = Path("unrealircd-tests")

    smoke_args = ["-v"]
    grep_pattern = "UnrealIRCd"

    @property
    def building_image(self) -> DockerImage:
        return UnrealIRCdDockerImage(self)

    @property
    def git_submodules(self):
        return super().git_submodules + [self.test_repo_subdir]

    @property
    def tp_modules(self) -> Path:
        return self.repo_dir / "src" / "modules" / "third"

    @property
    def build(self) -> str:
        test_repo = self.env.sandbox_path(self.test_repo_subdir).as_posix()
        settings = self.env.sandbox_path("unrealircd.config.settings").as_posix()
        return f"""\
# required for functional tests
cp -av {test_repo}/serverconfig/unrealircd/modules/*.c {self.tp_modules.as_posix()}/

# Use these settings to avoid user interaction
cp {settings} ./config.settings
./Config -quick

make
make pem # generate certificate files, used by functional tests
make install
"""

    @property
    def evaluate(self) -> str:
        test_repo = self.env.sandbox_path(self.test_repo_subdir).as_posix()
        inst_dir = (self.repo_dir / self.inst_dir).as_posix()
        return f"""
    unrealircd_test_dir={UnrealIRCdDockerImage.user_home}/unrealircd
    test -L $unrealircd_test_dir || ln -s {inst_dir} $unrealircd_test_dir
    cd {test_repo}
    ./run -services none
"""


class UnrealIRCdDockerImage(SubjectDockerImage):
    user = "unrealircd"
    user_home = "/home/" + user

    def __init__(self, props: Properties):
        super().__init__(props.name, props.env.traits())
        self.__props = props

    @property
    def apt_packages(self):
        if self.traits.isa == ISA.x86:
            return ["libsodium-dev:i386", "libargon2-0-dev:i386"]
        return ["libargon2-dev", "python"]

    @property
    def commands(self) -> List[str]:
        # Set up user permissions since we are using "unrealrcd" user
        mount_points = [p.as_posix() for p in self.__props.docker_volumes.values()]
        user_permissions = " && ".join(
            f"mkdir -p {dir} && chown {self.user}:{self.user} {dir}"
            for dir in mount_points
        )
        git_safe_directories = " && ".join(
            "git config --global --add safe.directory " + dir
            for dir in ([self.__props.env.root().as_posix()] + mount_points)
        )

        try:
            gid = os.getgid()
            uid = os.getuid()
        except AttributeError:
            gid = 10
            uid = 1000

        return super().commands + [
            f"RUN groupadd -f -g {gid} {self.user} && useradd -g {gid} -u {uid} {self.user} && mkdir {self.user_home} && chown {self.user}:{self.user} {self.user_home}",
            "RUN " + user_permissions,
            f"USER {self.user}",
            "RUN " + git_safe_directories,
        ]


if __name__ == "__main__":
    parse_subject_args(Properties)
