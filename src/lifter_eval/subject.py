from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Type

from .parallelize import Process

from .target import (
    ISA,
    REPO_ROOT,
    BuildDockerImage,
    Compiler,
    DockerImage,
    LLVMObfuscation,
    Pie,
    Strip,
    TargetEnv,
    Traits,
    sandbox_volume,
)


class Env:
    def __init__(
        self,
        traits: Traits,
        sandbox_root: Path,
        results_root: Path,
    ):
        self.__traits = traits
        self.__sandbox_root = sandbox_root
        self.__results_root = results_root

    def traits(self):
        return self.__traits

    def sandbox_path(self, subdir: Path) -> Path:
        return self.__sandbox_root / subdir

    def results_path(self, subdir: Path) -> Path:
        return self.__results_root / subdir

    def cc_var(self):
        return self.__traits.compiler.value

    def cxx_var(self):
        return {Compiler.gcc: "g++", Compiler.clang: "clang++", Compiler.icx: "icpx"}[
            self.__traits.compiler
        ]

    def cflags_var(self, exclude_pie=False):
        opts = []
        if self.__traits.isa == ISA.x86:
            opts.append("-m32")

        if not exclude_pie:
            if self.__traits.pie == Pie.pie:
                opts.append("-fpie")
            elif self.__traits.compiler == Compiler.clang:
                opts.append("-fno-pie")

        flags = self.__traits.flags
        if isinstance(flags, LLVMObfuscation):
            opts += {
                LLVMObfuscation.fla: ["-mllvm", "-fla"],
                LLVMObfuscation.sub: ["-mllvm", "-sub"],
                LLVMObfuscation.bcf: ["-mllvm", "-bcf", "-mllvm", "-bcf_prob=100"],
            }[flags]
        else:
            opts.append(f"-{flags.value}")

        return " ".join(opts)

    def ldflags_var(self, exclude_pie=False):
        opts = []
        if self.__traits.isa == ISA.x86:
            opts.append("-m32")

        if not exclude_pie:
            if self.__traits.pie == Pie.pie:
                opts.append("-pie")
            elif self.__traits.compiler == Compiler.clang:
                opts.append("-nopie")
            else:
                opts.append("-no-pie")

        return " ".join(opts)


class Properties:
    # To be overridden
    name: str

    def __init__(self, env: Env):
        self.__env = env

    @property
    def env(self) -> Env:
        return self.__env

    @property
    def traits(self) -> Traits:
        return self.__env.traits()


class BuildProperties(Properties):
    # To be overridden
    binary_path_in_repo: Path
    build: str

    @property
    def repo_subdir(self):
        return Path(self.name)

    @property
    def repo_dir(self):
        return self.env.sandbox_path(self.repo_subdir)

    @property
    def binary_path(self):
        return self.repo_dir / self.binary_path_in_repo

    @property
    def cleanup(self):
        return f"""\
cd {self.repo_dir.as_posix()}
git clean -dfx
"""

    @property
    def building_image(self) -> DockerImage:
        return BuildDockerImage(self.env.traits())


class SubjectProperties(BuildProperties):
    # To be overridden
    smoke_test: str
    evaluate: str
    afl_args: str


class Subject:
    def __init__(self, props: SubjectProperties):
        self.__props = props

    def name(self):
        return self.__props.name

    # def building_image(self) -> DockerImage:
    #    return self.__props.building_image

    def build_script(self, target_path: Path, strip: Strip) -> str:
        props = self.__props
        return f"""\
set -ex
{props.cleanup}
{props.build}
{self.__check_pie_snippet()}
{self.__check_isa_snippet()}
{self.__copy_and_maybe_strip_snippet(strip, target_path)}
"""

    def smoke_script(self, target_path: Path) -> str:
        return self.__run_test(target_path, self.__props.smoke_test)

    def evaluate_script(self, target_path: Path) -> str:
        return self.__run_test(target_path, self.__props.evaluate)

    def __run_test(self, target_path: Path, script: str) -> str:
        return f"""\
set -ex
cp {target_path.as_posix()} {self.__props.binary_path.as_posix()}
{script}
"""

    def __check_pie_snippet(self):
        expected_pie = self.__props.traits.pie
        pie_substr = {Pie.pie: "shared object", Pie.nopie: "executable"}[expected_pie]
        return f"file {self.__props.binary_path.as_posix()} | (grep -q 'LSB {pie_substr}' || (echo 'wrong resulting pie' >&2 && false))"

    def __check_isa_snippet(self):
        expected_isa = self.__props.traits.isa
        isa_substr = {
            ISA.x64: "x86-64",
            ISA.x86: "Intel 80386",
            ISA.arm64: "ARM aarch64",
            ISA.arm: "ARM",
        }[expected_isa]
        return f"file {self.__props.binary_path.as_posix()} | (grep -q ', {isa_substr},' || (echo 'wrong resulting isa' >&2 && false))"

    def __copy_and_maybe_strip_snippet(self, strip: Strip, target_path: Path):
        if strip == Strip.nostrip:
            return f"cp {self.__props.binary_path.as_posix()} {target_path.as_posix()}"
        return f"strip -s {self.__props.binary_path.as_posix()} -o {target_path.as_posix()}"


@dataclass
class DockerOptions:
    sandbox_volume: str = ""


def make_build_process(
    traits: Traits,
    strip: Strip,
    target_path: Path,
    properties: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions],
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, properties, docker_opts, target_path
    )
    script = subject.build_script(target_path, strip)
    return Process(shell_cmd, input=script.encode())


def make_smoke_process(
    traits: Traits,
    target_path: Path,
    properties: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, properties, docker_opts, target_path
    )
    script = subject.smoke_script(target_path)
    return Process(shell_cmd, input=script.encode())


def make_eval_process(
    traits: Traits,
    target_path: Path,
    properties: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, properties, docker_opts, target_path
    )
    script = subject.evaluate_script(target_path)
    return Process(shell_cmd, input=script.encode())


def _make_subject_env(traits: Traits, docker_opts: Optional[DockerOptions]):
    if docker_opts:
        return Env(
            traits,
            sandbox_root=Path(TargetEnv.root_dir) / "subjects",
            results_root=TargetEnv.results_dir,
        )
    else:
        return Env(
            traits,
            sandbox_root=REPO_ROOT / "subjects",
            results_root=REPO_ROOT / TargetEnv.results_subdir,
        )


def _make_subject(
    traits: Traits,
    properties: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions],
    binary_path: Path,
):
    shell = ["bash"]
    properties_instance = properties(_make_subject_env(traits, docker_opts))
    if docker_opts:
        if docker_opts.sandbox_volume:
            volume = sandbox_volume(traits.isa, traits.os)
        else:
            volume = None
        target_env = TargetEnv(properties_instance.building_image.name, volume)
        binary_path = target_env.host_path_in_results(binary_path)
        shell = target_env.make_cmd(shell)

    subject = Subject(properties_instance)
    return subject, shell, binary_path
