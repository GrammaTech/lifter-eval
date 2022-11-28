from pathlib import Path

from .parallelize import Process
from .target import (
    ISA,
    BuildDockerImage,
    Compiler,
    DockerImage,
    LLVMObfuscation,
    Pie,
    Strip,
    Target,
    TargetEnv,
    Traits,
    binary_name,
)


class Env:
    def __init__(self, traits: Traits):
        self.__traits = traits

    def traits(self):
        return self.__traits

    def sandbox_path(self, subdir: Path) -> Path:
        return Path(TargetEnv.root_dir) / "subjects" / subdir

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

        obf_flag_map = {
            LLVMObfuscation.fla: ["-mllvm", "-fla"],
            LLVMObfuscation.sub: ["-mllvm", "-sub"],
            LLVMObfuscation.bcf: ["-mllvm", "-bcf", "-mllvm", "-bcf_prob=100"],
        }
        obf_flags = obf_flag_map.get(self.__traits.flags)
        if obf_flags:
            opts += obf_flags
        else:
            opts.append(f"-{self.__traits.flags.value}")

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
    name: str = None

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
    binary_path_in_repo: Path = None
    build: str = None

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
    name: str = None
    smoke_test: str = None
    evaluate: str = None
    afl_args: str = None


class Subject:
    def __init__(self, props: SubjectProperties):
        self.__props = props

    def name(self):
        return self.__props.name

    def building_image(self) -> DockerImage:
        return self.__props.building_image

    def build(self, env: TargetEnv, strip: Strip) -> Process:
        props = self.__props
        cmd = env.make_cmd(["bash"])
        target = Target(self.name(), props.traits, strip)
        target_path = env.results_dir() / binary_name(target)
        script = f"""\
set -ex
{props.cleanup}
{props.build}
{self.__check_pie_snippet()}
{self.__check_isa_snippet()}
{self.__copy_and_maybe_strip_snippet(strip, target_path)}
"""
        return Process(cmd, input=script.encode())

    def smoke(self, env: TargetEnv, target_path: Path) -> Process:
        return self.__run_test(env, target_path, self.__props.smoke_test)

    def evaluate(self, env: TargetEnv, target_path: Path) -> Process:
        return self.__run_test(env, target_path, self.__props.evaluate)

    def __run_test(self, env: TargetEnv, target_path: Path, script: str) -> Process:
        cmd = env.make_cmd(["bash"])
        script = f"""\
set -ex
cp {env.path_in_results(target_path).as_posix()} {self.__props.binary_path.as_posix()}
{script}
"""
        return Process(cmd, input=script.encode())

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
