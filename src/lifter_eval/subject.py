from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain
import os
from pathlib import Path
from shlex import quote
from typing import Callable, Dict, List, Optional, Type

from .docker import (
    DOCKER_ROOT,
    HOST_ROOT,
    RESULTS_SUBDIR,
    BuildDockerImage,
    DockerImage,
    DockerOptions,
    FortranDockerImage,
    GoDockerImage,
    HaskellDockerImage,
    OcamlDockerImage,
    Runner,
)
from .parallelize import Process
from .traits import ISA, OS, Compiler, LLVMObfuscation, Optimization, Pie, Spec, Traits


SUBJECTS_SUBDIR = "subjects"
SUBJECTS_DIR = HOST_ROOT / SUBJECTS_SUBDIR

BINARY_EXT = ".elf"
SMOKE_TEST_EXT = ".errno"
FUNCTIONAL_TEST_EXT = ".func"
_SUBJECT_PY_EXT = ".py"

SO_SUBJECTS = [
    "libreoffice",
    "libzmq",
    "poppler",
]


def all_subjects():
    result = []
    for f in os.listdir(SUBJECTS_DIR):
        name, ext = os.path.splitext(f)
        if ext in [_SUBJECT_PY_EXT, ".sh"]:
            result.append(name)
    result.sort()
    return result


class Env:
    def __init__(self, traits: Traits, root: Path):
        self.__traits = traits
        self.__root = root

    def traits(self):
        return self.__traits

    def root(self) -> Path:
        return self.__root

    def sandbox_path(self, subdir: Path) -> Path:
        return self.__root / SUBJECTS_SUBDIR / subdir

    def results_path(self, subdir: Path) -> Path:
        return self.__root / RESULTS_SUBDIR / subdir


class Properties:
    # To be overridden
    name: str
    supported_traits = Spec()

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
    @property
    def build(self):
        return "make"

    build_subdir = Path()
    cleanup_exclude_patterns: List[str] = []

    @property
    def binary_name(self):
        return self.name

    @property
    def binary_path_in_repo(self) -> Path:
        return self.build_subdir / self.binary_name

    @property
    def build_variables(self) -> Dict[str, str]:
        return {}

    @property
    def check_built_binary(self) -> str:
        return "\n".join(
            [
                check_pie_bash_snippet(self.binary_path, self.traits.pie),
                check_isa_bash_snippet(self.binary_path, self.traits.isa),
            ]
        )

    @property
    def repo_subdir(self):
        return Path(self.name)

    @property
    def repo_dir(self):
        return self.env.sandbox_path(self.repo_subdir)

    @property
    def git_submodules(self) -> List[Path]:
        return [self.repo_subdir]

    @property
    def binary_path(self):
        return self.repo_dir / self.binary_path_in_repo

    @property
    def init_filesystem(self):
        def init_submodule(submodule: Path):
            root = self.env.root().as_posix()
            submodule_subdir = (SUBJECTS_SUBDIR / submodule).as_posix()
            return f"""\
if git -C {root} cat-file -t HEAD:{submodule_subdir} | grep tree -q; then
    git -C {root} checkout -- {submodule_subdir}
else
    git -C {root} submodule update --init --recursive {submodule_subdir}
fi"""

        safe_dirs = [self.env.root()] + [
            self.env.root() / SUBJECTS_SUBDIR / s for s in self.git_submodules
        ]
        safe_dir_cmds = [
            f"git config --global --add safe.directory " + d.as_posix()
            for d in safe_dirs
        ]
        return "\n".join(chain(safe_dir_cmds, map(init_submodule, self.git_submodules)))

    @property
    def patch(self):
        def patch_submodule(submodule: Path):
            patch_file_name = Path(submodule.as_posix().replace("/", ".") + ".patch")
            host_patch_path = SUBJECTS_DIR / patch_file_name
            if not host_patch_path.exists():
                return ""
            repo_path = self.env.sandbox_path(submodule).as_posix()
            patch_path = self.env.sandbox_path(patch_file_name).as_posix()
            return (
                f"git -C {repo_path} checkout -- ."
                f" && git -C {repo_path} apply {patch_path}"
            )

        return "\n".join(map(patch_submodule, self.git_submodules))

    @property
    def cleanup(self):
        def clean_submodule(submodule: Path):
            git_root = self.env.sandbox_path(submodule).as_posix()
            result = f"git -C {git_root} clean -dfx"
            if exclude := " ".join(
                "-e " + quote(p) for p in self.cleanup_exclude_patterns
            ):
                result += " " + exclude
            return result

        return "\n".join(map(clean_submodule, self.git_submodules))

    @property
    def building_image(self) -> DockerImage:
        traits = self.env.traits()
        if traits.compiler == Compiler.go:
            return GoDockerImage("build", traits)
        elif traits.compiler == Compiler.ghc:
            return HaskellDockerImage("build", traits)
        elif traits.compiler == Compiler.ocaml:
            return OcamlDockerImage("build", traits)
        elif traits.compiler == Compiler.gfortran:
            return FortranDockerImage("build", traits)
        return BuildDockerImage(self.env.traits())

    @property
    def docker_volume_suffix(self) -> str:
        traits = self.traits
        compiler = traits.compiler.value
        if traits.flags in LLVMObfuscation:
            compiler = "ollvm"
        return f".{traits.isa.value}.{traits.os.value}.{compiler}"

    @property
    def docker_volumes(self) -> Dict[str, Path]:
        suffix = self.docker_volume_suffix
        return {f"{s}{suffix}": self.env.sandbox_path(s) for s in self.git_submodules}

    @property
    def docker_hostname(self) -> Optional[str]:
        return None


class SmokeTestProperties(BuildProperties):
    smoke_expected_code = 0
    smoke_stdin = ""

    @property
    def smoke_args(self) -> List[str]:
        return []

    @property
    def smoke_test_binary(self):
        return self.binary_path

    @property
    def smoke_test(self) -> str:
        smoke_cmd = [self.smoke_test_binary.as_posix()] + self.smoke_args
        smoke_shell_cmd = " ".join(map(quote, smoke_cmd))
        expected_code = self.smoke_expected_code
        if expected_code:
            smoke_shell_cmd += f"; test $? == {expected_code}"
        if stdin := self.smoke_stdin:
            if expected_code:
                smoke_shell_cmd = _bash_output_group(smoke_shell_cmd)
            smoke_shell_cmd += " <<< " + quote(stdin)
        return smoke_shell_cmd


def _bash_output_group(script: str):
    return "{ " + script + "; }"


class SmokeTestWithGrepMixin(SmokeTestProperties):
    # To be overridden
    grep_pattern: str
    grep_stderr = False
    grep_stdin = False

    @property
    def smoke_test(self) -> str:
        out = f"{self.smoke_test_binary.as_posix()}.smoke-test.stdout"
        smoke_test = super().smoke_test
        if self.smoke_expected_code and not self.smoke_stdin:
            smoke_test = _bash_output_group(smoke_test)

        # Do not use piping (|) here because it hides crashes (segfaults).
        # Also, make original output visible (use `tee`).
        fd = "2" if self.grep_stderr else "0" if self.grep_stdin else ""
        grep = f"grep -q '{self.grep_pattern}' {out}"
        return smoke_test + f" {fd}> >(tee {out}) && {grep}"


class SubjectProperties(SmokeTestProperties):
    # To be overridden
    @property
    def evaluate(self) -> str:
        return ""

    @property
    def evaluate_subdir(self) -> Path:
        return self.repo_subdir

    @property
    def afl_args(self) -> List[str]:
        return self.smoke_args

    @property
    def afl_fuzz(self) -> str:
        result = f"timeout 2m tools/afl-fuzz-smoke.sh {self.binary_path.as_posix()}"
        if self.afl_args:
            result += " " + " ".join(map(quote, self.afl_args))
        return result


class CProperties(SubjectProperties):
    supported_traits = Spec(
        os_list=[OS.ubuntu20, OS.ubuntu16],
        compilers=[Compiler.gcc, Compiler.clang, Compiler.icx],
    )

    @property
    def cc(self):
        return self.traits.compiler.value

    @property
    def cxx(self):
        all = {Compiler.gcc: "g++", Compiler.clang: "clang++", Compiler.icx: "icpx"}
        return all.get(self.traits.compiler, "")

    @property
    def cflags(self) -> List[str]:
        result = []
        if self.traits.isa == ISA.x86:
            result.append("-m32")

        if cflags_pie := self.cflags_pie:
            result.append(cflags_pie)

        flags = self.traits.flags
        if isinstance(flags, LLVMObfuscation):
            result += self.cflags_obfuscate
        else:
            result.append(f"-{flags.value}")
        return result

    @property
    def ldflags(self):
        result = []
        if self.traits.isa == ISA.x86:
            result.append("-m32")
        if ldflags_pie := self.ldflags_pie:
            result.append(ldflags_pie)
        return result

    @property
    def cflags_pie(self) -> str:
        return "-fpie" if self.traits.pie == Pie.pie else "-fno-pie"

    @property
    def cflags_obfuscate(self) -> List[str]:
        flags = self.traits.flags
        if not isinstance(flags, LLVMObfuscation):
            return []
        return {
            LLVMObfuscation.fla: ["-mllvm", "-fla"],
            LLVMObfuscation.sub: ["-mllvm", "-sub"],
            LLVMObfuscation.bcf: ["-mllvm", "-bcf", "-mllvm", "-bcf_prob=100"],
        }[flags]

    @property
    def ldflags_pie(self) -> str:
        if self.traits.pie == Pie.pie:
            return "-pie"
        elif self.traits.compiler == Compiler.clang:
            return "-nopie"
        else:
            return "-no-pie"

    @property
    def build_variables(self) -> Dict[str, str]:
        c_cxx_flags = " ".join(self.cflags)
        return {
            "CC": self.cc,
            "CXX": self.cxx,
            "CFLAGS": c_cxx_flags,
            "CXXFLAGS": c_cxx_flags,
            "LDFLAGS": " ".join(self.ldflags),
        }


class GoProperties(SubjectProperties):
    supported_traits = Spec(
        [ISA.x64], [OS.ubuntu20], [Compiler.go], optimizations=[Optimization._0]
    )
    cache_subdir = ".gocache"
    cleanup_exclude_patterns = ["/" + cache_subdir]

    @property
    def build_variables(self) -> Dict[str, str]:
        result = {"GOMODCACHE": (self.repo_dir / self.cache_subdir).as_posix()}
        if self.traits.pie == Pie.pie:
            result["GOFLAGS"] = "-buildmode=pie"
        return result


class HaskellProperties(SubjectProperties):
    supported_traits = Spec(
        [ISA.x64],
        [OS.ubuntu20],
        [Compiler.ghc],
        [Pie.nopie],
        optimizations=[Optimization._0, Optimization._1, Optimization._2],
    )
    build_subdir = Path("bin")
    stack_root = ".stack"
    cleanup_exclude_patterns = ["/" + stack_root]

    @property
    def build(self) -> str:
        stack_root = (self.repo_dir / self.stack_root).as_posix()
        ghc_opts = "--ghc-options " + quote(self.ghc_options)
        bin_path = self.build_subdir.as_posix()
        return (
            f"mkdir -p {bin_path}\n"
            f"stack --stack-root {stack_root} --local-bin-path {bin_path} build {ghc_opts} --copy-bins --no-strip"
        )

    @property
    def ghc_options(self) -> str:
        # return "-pie -fPIC" if self.traits.pie == Pie.pie else "-no-pie"
        # return "-optc-pie -optl-pie" if self.traits.pie == Pie.pie else "-no-pie"
        return f"-{self.traits.flags.value}"


class OcamlProperties(SubjectProperties):
    supported_traits = Spec(
        [ISA.x64],
        [OS.ubuntu20],
        [Compiler.ocaml],
        [Pie.pie],
        optimizations=[Optimization._1],
    )
    build_subdir = Path("build") / "bin"

    @property
    def build(self) -> str:
        build_dir = self.build_subdir.parent.as_posix()
        return (
            f"mkdir -p {build_dir}\n"
            f"opam install -y --debug --destdir {build_dir} {self.name}\n"
        )


class FortranProperties(SubjectProperties):
    supported_traits = Spec(
        [ISA.x64],
        [OS.ubuntu20, OS.ubuntu16],
        [Compiler.gfortran],
        optimizations=[o for o in Optimization],
    )

    @property
    def compiler_flags(self) -> List[str]:
        flags = [f"-{self.traits.flags.value}"]
        if self.traits.pie == Pie.pie:
            flags += ["-fpie", "-pie"]
        else:
            flags += ["-fno-pie", "-no-pie"]
        return flags + ["-o", self.binary_name]

    @property
    def build(self) -> str:
        flags = " ".join(map(quote, self.compiler_flags))
        return f"{self.traits.compiler.value} {flags} {self.name}.f90"


def try_load_properties(subject: str) -> Optional[Type[SubjectProperties]]:
    py_path = SUBJECTS_DIR / (subject + _SUBJECT_PY_EXT)
    if not py_path.exists():
        return None

    spec = spec_from_file_location(subject, py_path)
    if spec is None or spec.loader is None:
        raise Exception(f"cannot get python module spec from '{py_path}'")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Properties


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
{props.init_filesystem}
{props.cleanup}
{props.patch}
cd {props.repo_dir.as_posix()}
{self.__call_build()}
{props.check_built_binary}
cp {props.binary_path.as_posix()} {target_path.as_posix()}
"""

    def smoke_script(self, target_path: Path) -> str:
        return self.__run_test(
            target_path, SMOKE_TEST_EXT, self.__props.smoke_test, self.__props.repo_dir
        )

    def evaluate_script(self, target_path: Path) -> str:
        evaluate = self.__props.evaluate
        if not evaluate:
            raise Exception(f"no functional tests exist for '{self.__props.name}'")

        cmd = "bash -e -c " + quote(evaluate)
        evaluate = _wrap_with_timeout(target_path.as_posix(), cmd)

        post_sanity_check = f"""\
if ! diff -q {target_path.as_posix()} {self.__props.binary_path.as_posix()}; then
    echo "the target has been modified (rebuilt?) while running the test suite" >&2 && false
fi
"""
        cwd = self.__props.env.sandbox_path(self.__props.evaluate_subdir)
        return self.__run_test(
            target_path, FUNCTIONAL_TEST_EXT, evaluate, cwd, post_sanity_check
        )

    def afl_fuzz_script(self, target_path: Path) -> str:
        afl_fuzz = self.__props.afl_fuzz
        if afl_fuzz is None:
            raise Exception(f"no AFL for '{self.__props.name}'")
        return self.__run_test(
            target_path, SMOKE_TEST_EXT, afl_fuzz, self.__props.repo_dir
        )

    def __run_test(
        self,
        target_path: Path,
        result_ext: str,
        script: str,
        cwd: Path,
        post_sanity_check="",
    ) -> str:
        return f"""\
set -ex
cp {target_path.as_posix()} {self.__props.binary_path.as_posix()}
cd {cwd.as_posix()}
set +e
{script}
test_result=$?
set -e
{post_sanity_check}
echo $test_result > {target_path.as_posix()}{result_ext}
exit $test_result
"""

    def __call_build(self):
        props = self.__props
        if vars := props.build_variables:
            bash_vars = " ".join(f"{k}={quote(v)}" for k, v in vars.items())
            return "function build(){\n" + props.build + "\n}\n" + bash_vars + " build"
        return props.build


def check_pie_bash_snippet(path: Path, expected_pie: Pie):
    pie_substr = {Pie.pie: "(shared object|pie)", Pie.nopie: "executable"}[expected_pie]
    return f"file {path.as_posix()} | (grep -q -E 'LSB {pie_substr}' || (echo 'unexpected resulting pie' >&2 && false))"


def check_isa_bash_snippet(path: Path, expected_isa: ISA):
    isa_bits = 32 if expected_isa in [ISA.x86, ISA.arm] else 64
    isa_bits_regex = f"ELF {isa_bits}-bit"
    isa_arch_regex = {
        ISA.x64: ", x86-64,",
        ISA.x86: ", Intel 80386,",
        ISA.arm64: ", ARM aarch64,",
        ISA.arm: ", ARM,",
    }[expected_isa]
    return " && ".join(
        f"file {path.as_posix()} | (grep -q '{regex}' || (echo '{msg}' >&2 && false))"
        for regex, msg in [
            (isa_bits_regex, "unexpected bit-size"),
            (isa_arch_regex, "unexpected acrchitecture"),
        ]
    )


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


def make_build_process(
    traits: Traits,
    target_path: Path,
    prop_cls: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions],
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, prop_cls, docker_opts, target_path
    )
    script = subject.build_script(target_path)
    return Process(shell_cmd, input=script.encode())


def make_smoke_process(
    traits: Traits,
    target_path: Path,
    prop_cls: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, prop_cls, docker_opts, target_path
    )
    script = subject.smoke_script(target_path)
    return Process(shell_cmd, input=script.encode())


def make_eval_process(
    traits: Traits,
    target_path: Path,
    prop_cls: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, prop_cls, docker_opts, target_path
    )
    script = subject.evaluate_script(target_path)
    return Process(shell_cmd, input=script.encode())


def make_afl_fuzz_process(
    traits: Traits,
    target_path: Path,
    prop_cls: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
) -> Process:
    subject, shell_cmd, target_path = _make_subject(
        traits, prop_cls, docker_opts, target_path
    )
    script = subject.afl_fuzz_script(target_path)
    return Process(shell_cmd, input=script.encode())


def make_environment(traits: Traits, docker_opts: Optional[DockerOptions]) -> Env:
    root = DOCKER_ROOT if docker_opts else HOST_ROOT
    return Env(traits, root)


def make_properties(
    traits: Traits,
    prop_cls: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions] = None,
):
    return prop_cls(make_environment(traits, docker_opts))


def _make_subject(
    traits: Traits,
    prop_cls: Type[SubjectProperties],
    docker_opts: Optional[DockerOptions],
    binary_path: Path,
):
    shell = ["bash"]
    properties = make_properties(traits, prop_cls, docker_opts)
    if docker_opts:
        volumes = {str(HOST_ROOT): DOCKER_ROOT}
        volumes.update(properties.docker_volumes)
        docker_runner = Runner(properties.building_image.name, volumes)
        binary_path = docker_runner.host_path_in_results(binary_path)
        shell = docker_runner.make_cmd(shell, hostname=properties.docker_hostname)

    subject = Subject(properties)
    return subject, shell, binary_path


RegisterHandlerT = Callable[[Type[SubjectProperties]], None]


class Registry:
    def __init__(self):
        self.__handlers: List[RegisterHandlerT] = []

    def add_handler(self, handler: RegisterHandlerT):
        self.__handlers.append(handler)

    def register(self, props: Type[SubjectProperties]):
        for handler in self.__handlers:
            handler(props)


_registry = Registry()


def register(props: Type[SubjectProperties]):
    """Decorator to register `Properties`"""
    _registry.register(props)


def properties_hook(handler: RegisterHandlerT):
    """Decorator to handle registered `SubjectProperties`"""
    _registry.add_handler(handler)
