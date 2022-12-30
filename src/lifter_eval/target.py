from abc import ABC, abstractmethod
from collections import defaultdict
from enum import Enum
from dataclasses import dataclass
import itertools
from pathlib import Path
import shlex
from typing import Iterable, List, Optional, Sequence, Tuple, Union


REPO_ROOT = Path(__file__).absolute().parent.parent.parent


class ISA(Enum):
    x64 = "x86_64"
    x86 = "x86"
    arm64 = "aarch64"
    arm = "arm"


class OS(Enum):
    ubuntu16 = "ubuntu16"
    ubuntu20 = "ubuntu20"


class Pie(Enum):
    pie = "pie"
    nopie = "nopie"


class Compiler(Enum):
    gcc = "gcc"
    clang = "clang"
    icx = "icx"


class Optimization(Enum):
    _0 = "O0"
    _1 = "O1"
    _2 = "O2"
    _3 = "O3"
    s = "Os"
    fast = "Ofast"


class LLVMObfuscation(Enum):
    fla = "fla"
    sub = "sub"
    bcf = "bcf"


class Strip(Enum):
    strip = "strip"
    nostrip = "nostrip"


ICX_IMAGE_SUFFIX = ".icx"


def sandbox_volume(isa: ISA, os: OS):
    return f"sandbox.{isa.value}.{os.value}"


class TargetEnv:
    root_dir = "/lifter-eval"
    results_subdir = "results"
    results_dir = Path(root_dir) / results_subdir

    def __init__(
        self,
        image: str,
        sandbox_volume: Optional[str] = None,
    ):
        self.__sandbox_volume = sandbox_volume
        self.__image = image

    def sandbox_volume(self):
        return self.__sandbox_volume

    def host_path_in_results(self, host_path: Path) -> Path:
        abs_host_path = host_path.absolute()
        abs_host_results = REPO_ROOT / self.results_subdir
        try:
            under_results = abs_host_path.relative_to(abs_host_results)
        except ValueError:
            raise Exception(f"path {host_path} must be relative to {abs_host_results}")
        return self.results_dir / under_results

    def make_cmd(self, cmd, env=None, hostname=None):
        return self.__docker_run_cmd(cmd, env, hostname)

    def __docker_run_cmd(self, cmd, env=None, hostname=None):
        if self.__image.endswith(ICX_IMAGE_SUFFIX):
            cmd = _as_bash_args(
                [". /opt/intel/oneapi/setvars.sh", " ".join(map(shlex.quote, cmd))]
            )

        result = ["docker", "run", "--rm", "-i", "-w", self.root_dir]
        if env:
            result.extend(
                itertools.chain(*(["-e", f"{k}={v}"] for k, v in env.items()))
            )
        if hostname:
            result += ["--hostname", hostname]

        volumes = {self.__sandbox_volume or str(REPO_ROOT): self.root_dir}
        if self.__sandbox_volume:
            results_volume = f"{REPO_ROOT / self.results_subdir}"
            volumes[results_volume] = self.results_dir.as_posix()
        result.extend(
            itertools.chain(*(["-v", f"{k}:{v}"] for k, v in volumes.items()))
        )

        result += [self.__image] + cmd
        return result


def _as_bash_args(cmds):
    return ["bash", "-x", "-c", " && ".join(cmds)]


@dataclass
class Traits:
    isa: ISA = ISA.x64
    os: OS = OS.ubuntu20
    compiler: Compiler = Compiler.gcc
    pie: Pie = Pie.nopie
    flags: Union[Optimization, LLVMObfuscation] = Optimization._0


class Target:
    def __init__(self, subject: str, traits=Traits(), strip: Strip = Strip.nostrip):
        self.isa = traits.isa
        self.os = traits.os
        self.compiler = traits.compiler
        self.pie = traits.pie
        self.flags = traits.flags
        self.subject = subject
        self.strip = strip


MakeTargetT = Tuple[Target, str]


def binary_base(t: Target):
    compiler = "ollvm" if t.flags in LLVMObfuscation else t.compiler.value
    return (
        f"{t.isa.value}.{t.os.value}"
        f".{t.subject}.{compiler}.{t.flags.value}.{t.pie.value}"
        f".{t.strip.value}"
    )


BINARY_EXT = ".elf"
SMOKE_TEST_EXT = ".errno"
FUNCTIONAL_TEST_EXT = ".func"


def binary_name(t: Target):
    return binary_base(t) + BINARY_EXT


def is_binary_target(ext: str):
    return ext == BINARY_EXT


def parse_smoke_target(ext: str) -> Optional[str]:
    suffix = SMOKE_TEST_EXT
    return ext[: -len(suffix)] if ext.endswith(suffix) else None


def parse_eval_target(ext: str):
    suffix = FUNCTIONAL_TEST_EXT
    return ext[: -len(suffix)] if ext.endswith(suffix) else None


def group_targets_by_env(
    targets: Sequence[Target],
    target_ext: List[str],
    use_sandbox_volume: bool = False,
    batch: bool = False,
    image: Optional[str] = None,
) -> Iterable[Tuple[TargetEnv, List[MakeTargetT]]]:
    """Group targets by docker image and (maybe) sandbox volume so they
    could be made with one `make` call
    """
    if not batch:
        return (
            (
                TargetEnv(
                    image or _image(t, ext),
                    sandbox_volume(t.isa, t.os) if use_sandbox_volume else None,
                ),
                [(t, ext)],
            )
            for ext in target_ext
            for t in targets
        )

    if image:
        targets_by_image = [(image, list(itertools.product(targets, target_ext)))]
    else:
        targets_by_image = list(_group_targets_by_image(targets, target_ext))
    if not use_sandbox_volume:
        return (
            (TargetEnv(image), targets)
            for image, targets in targets_by_image
        )

    result: List[Tuple[TargetEnv, List[MakeTargetT]]] = []
    for image, make_targets in targets_by_image:
        target_volumes = defaultdict(list)
        for t, ext in make_targets:
            target_volumes[sandbox_volume(t.isa, t.os)].append((t, ext))
        result.extend(
            (TargetEnv(image, sandbox_volume_name), targets)
            for sandbox_volume_name, targets in target_volumes.items()
        )
    return result


def _group_targets_by_image(targets, exts) -> Iterable[Tuple[str, List[MakeTargetT]]]:
    group_by_image = defaultdict(list)
    for t in targets:
        for ext in exts:
            image = _image(t, ext)
            group_by_image[image].append((t, ext))

    return group_by_image.items()


def _image(target: Target, ext: str):
    if ext in [".dyninst.rewritten", ".dyninst.afl"]:
        suffix = "dyninst"
    elif ext in [".e9patch.rewritten", ".e9patch.afl"]:
        suffix = "e9patch"
    elif ext in [".egalito.rewritten", ".egalito.afl"]:
        suffix = "egalito"
    elif ext in [".revng.rewritten"]:
        suffix = "revng"
    elif ext == ".zipr.rewritten":
        suffix = "zipr"
    elif ext == ".zipr.afl":
        suffix = "zafl"
    elif ext in [".ddisasm.S", ".ddisasm.att.S"]:
        suffix = ""
    else:
        return generic_build_image(
            target.isa, target.os, target.compiler, target.flags, ext
        )

    result = DockerImage.ROOT_IMAGE
    if suffix:
        result += "/" + suffix
    return result


def generic_build_image(
    isa: ISA,
    os: OS,
    compiler: Compiler,
    flags: Union[Optimization, LLVMObfuscation],
    ext: str,
):
    isa_tag = isa.value
    suffix = f"build:{isa_tag}.{os.value}"
    if compiler == Compiler.icx:
        suffix += ICX_IMAGE_SUFFIX
    elif is_binary_target(ext) and flags in LLVMObfuscation:
        suffix += ".ollvm"
    return DockerImage.ROOT_IMAGE + "/" + suffix


class DockerImage(ABC):
    ROOT_IMAGE = "registry.gitlab.com/grammatech/lifter-eval"

    @property
    @abstractmethod
    def name(self) -> str:
        ...


class BuildDockerImage(DockerImage):
    def __init__(self, traits: Traits):
        self.__traits = traits

    @property
    def name(self) -> str:
        suffix = f"{self.__traits.isa.value}.{self.__traits.os.value}"
        if self.__traits.compiler == Compiler.icx:
            suffix += ".icx"
        elif self.__traits.flags in LLVMObfuscation:
            suffix += ".ollvm"
        return self.ROOT_IMAGE + "/build:" + suffix
