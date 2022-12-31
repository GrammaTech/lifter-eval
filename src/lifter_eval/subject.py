from dataclasses import dataclass
from pathlib import Path
from shlex import quote
from typing import List, Optional, Type

from .parallelize import Process

from .target import (
    FUNCTIONAL_TEST_EXT,
    ISA,
    REPO_ROOT,
    SMOKE_TEST_EXT,
    BuildDockerImage,
    Compiler,
    DockerImage,
    LLVMObfuscation,
    Pie,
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


class SmokeTestProperties(BuildProperties):
    smoke_args: List[str] = []

    @property
    def smoke_test_binary(self):
        return self.binary_path

    @property
    def smoke_test(self) -> str:
        smoke_cmd = [self.smoke_test_binary.as_posix()] + self.smoke_args
        smoke_shell_cmd = quote(" ".join(map(quote, smoke_cmd)))
        return f"script -e -q -c {smoke_shell_cmd} /dev/stderr < /dev/null"


class SmokeTestWithGrepMixin(SmokeTestProperties):
    # To be overridden
    grep_pattern: str

    @property
    def smoke_test(self) -> str:
        return (
            super().smoke_test
            + f" | grep -q '{self.grep_pattern}'; exit ${{PIPESTATUS[0]}}"
        )


class SubjectProperties(SmokeTestProperties):
    # To be overridden
    evaluate: Optional[str] = None

    @property
    def afl_args(self) -> List[str]:
        return self.smoke_args

    @property
    def afl_fuzz(self) -> str:
        result = f"timeout 2m tools/afl-fuzz-smoke.sh {self.binary_path.as_posix()}"
        if self.afl_args:
            result += " " + " ".join(map(quote, self.afl_args))
        return result


class Subject:
    def __init__(self, props: SubjectProperties):
        self.__props = props

    def name(self):
        return self.__props.name

    # def building_image(self) -> DockerImage:
    #    return self.__props.building_image

    def build_script(self, target_path: Path) -> str:
        props = self.__props
        return f"""\
set -ex
{props.cleanup}
{props.build}
{self.__check_pie_snippet()}
{self.__check_isa_snippet()}
cp {props.binary_path.as_posix()} {target_path.as_posix()}
"""

    def smoke_script(self, target_path: Path) -> str:
        return self.__run_test(target_path, SMOKE_TEST_EXT, self.__props.smoke_test)

    def evaluate_script(self, target_path: Path) -> str:
        evaluate = self.__props.evaluate
        if evaluate is None:
            raise Exception(f"no functional tests exist for '{self.__props.name}'")

        cmd = "bash -c " + quote(evaluate)
        evaluate = _wrap_with_timeout(target_path.as_posix(), cmd)
        return self.__run_test(target_path, FUNCTIONAL_TEST_EXT, evaluate)

    def afl_fuzz_script(self, target_path: Path) -> str:
        afl_fuzz = self.__props.afl_fuzz
        if afl_fuzz is None:
            raise Exception(f"no AFL for '{self.__props.name}'")
        return self.__run_test(target_path, SMOKE_TEST_EXT, afl_fuzz)

    def __run_test(self, target_path: Path, result_ext: str, script: str) -> str:
        return f"""\
set -ex
cp {target_path.as_posix()} {self.__props.binary_path.as_posix()}
set +e
({script})
test_result=$?
set -e
echo $test_result > {target_path.as_posix()}{result_ext}
exit $test_result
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


def _wrap_with_timing(target_path: str, cmd: str) -> str:
    return f"/usr/bin/time -v -o {target_path}.time -- {cmd}"


def _wrap_with_timeout(target_path: str, cmd: str, timeout="1h") -> str:
    timeout_cmd = f"timeout {timeout} {cmd}"
    timeout_file = f"{target_path}.timeout"
    timeout_exit_code = 124
    return f"""\
rm -f {timeout_file}; \
{_wrap_with_timing(target_path, timeout_cmd)} \
|| (/usr/bin/test $? == {timeout_exit_code} \
&& echo "timed out: {timeout}" \
&& echo {timeout} > {timeout_file} \
&& exit {timeout_exit_code})\
"""


@dataclass
class DockerOptions:
    sandbox_volume: str = ""


def make_build_process(
    traits: Traits,
    target_path: Path,
    properties: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions],
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, properties, docker_opts, target_path
    )
    script = subject.build_script(target_path)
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


def make_afl_fuzz_process(
    traits: Traits,
    target_path: Path,
    properties: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, properties, docker_opts, target_path
    )
    script = subject.afl_fuzz_script(target_path)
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
