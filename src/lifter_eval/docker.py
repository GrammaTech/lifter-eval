from abc import ABC, abstractmethod
from dataclasses import dataclass
import itertools
from pathlib import Path
import shlex
import subprocess
from typing import Dict, List, Optional

from .parallelize import print_cmd
from .traits import ISA, OS, Compiler, LLVMObfuscation, Traits


RESULTS_SUBDIR = "results"

HOST_ROOT = Path(__file__).absolute().parent.parent.parent
HOST_RESULTS = HOST_ROOT / RESULTS_SUBDIR

DOCKER_ROOT = Path("/lifter-eval")
DOCKER_RESULTS = DOCKER_ROOT / RESULTS_SUBDIR

ICX_IMAGE_SUFFIX = ".icx"


def sandbox_volume(isa: ISA, os: OS):
    return f"sandbox.{isa.value}.{os.value}"


@dataclass
class DockerOptions:
    pass


class Runner:
    def __init__(
        self,
        image: str,
        volumes: Dict[str, Path] = {},
    ):
        self.__image = image
        self.__volumes = volumes

    def host_path_in_results(self, host_path: Path) -> Path:
        abs_host_path = host_path.absolute()
        try:
            under_results = abs_host_path.relative_to(HOST_RESULTS)
        except ValueError:
            raise Exception(f"path {host_path} must be relative to {HOST_RESULTS}")
        return DOCKER_RESULTS / under_results

    def make_cmd(self, cmd, env=None, hostname=None):
        return self.__docker_run_cmd(cmd, env, hostname)

    def __docker_run_cmd(self, cmd, env=None, hostname=None):
        if self.__image.endswith(ICX_IMAGE_SUFFIX):
            cmd = _as_bash_args(
                [". /opt/intel/oneapi/setvars.sh", " ".join(map(shlex.quote, cmd))]
            )

        result = ["docker", "run", "--rm", "-i", "-w", DOCKER_ROOT.as_posix()]

        # make git work when we map a docker volume as a git submodule
        container_env = {"GIT_DISCOVERY_ACROSS_FILESYSTEM": 1}
        if env:
            container_env.update(env)
        result.extend(
            itertools.chain(*(["-e", f"{k}={v}"] for k, v in container_env.items()))
        )
        if hostname:
            result += ["--hostname", hostname]

        result.extend(
            itertools.chain(
                *(["-v", f"{k}:{v.as_posix()}"] for k, v in self.__volumes.items())
            )
        )

        result += [self.__image] + cmd
        return result


def _as_bash_args(cmds):
    return ["bash", "-x", "-c", " && ".join(cmds)]


class DockerImage(ABC):
    ROOT_IMAGE = "registry.gitlab.com/grammatech/lifter-eval"

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def build(self, dry_run: bool):
        ...


class GenericDockerImage(DockerImage):
    @property
    def name(self) -> str:
        return self.ROOT_IMAGE

    def build(self, dry_run: bool):
        cwd = HOST_ROOT / "compilers"
        _build_docker_image(isa=ISA.x64, image_name=self.name, cwd=cwd, dry_run=dry_run)


class BuildDockerImage(DockerImage):
    def __init__(self, traits: Traits):
        self.__traits = traits

    @property
    def name(self) -> str:
        return f"{self.ROOT_IMAGE}/build:{_traits_image_suffix(self.__traits)}"

    def build(self, dry_run: bool):
        isa = self.__traits.isa
        _build_docker_image(
            isa=isa,
            image_name=self.name,
            cwd=HOST_ROOT / "compilers",
            docker_file=self.__build_docker_file_name(),
            dry_run=dry_run,
        )

    def __build_docker_file_name(self):
        isa = self.__traits.isa
        os = self.__traits.os
        compiler = self.__traits.compiler
        isa_file_name = isa.value
        compiler_file_name = compiler.value
        if compiler in [Compiler.clang, Compiler.gcc]:
            if self.__traits.flags in LLVMObfuscation:
                compiler_file_name = "ollvm"
            else:
                if isa in [ISA.x64, ISA.arm64, ISA.arm]:
                    isa_file_name = "x86_64"
                    if os != OS.ubuntu16:
                        isa_file_name += "_arm"
                compiler_file_name = "clang_gcc"

        return f"Dockerfile.build.{isa_file_name}.{os.value}.{compiler_file_name}"


def _traits_image_suffix(traits: Traits):
    suffix = f"{traits.isa.value}.{traits.os.value}"
    if traits.compiler == Compiler.icx:
        suffix += ".icx"
    elif traits.flags in LLVMObfuscation:
        suffix += ".ollvm"
    return suffix


def _build_docker_image(
    isa,
    image_name,
    cwd: Optional[Path] = None,
    docker_file: Optional[Path] = None,
    content: Optional[bytes] = None,
    dry_run: bool = False,
):
    assert not docker_file or not content
    platform_map = {
        ISA.x64: "linux/amd64",
        ISA.x86: "linux/amd64",
        ISA.arm64: "linux/arm64",
        ISA.arm: "linux/arm/v7",
    }
    cmd = [
        "docker",
        "buildx",
        "build",
        "--platform",
        platform_map[isa],
        "-t",
        image_name,
    ]
    if content:
        cmd += ["-"]
        input = content
    else:
        if docker_file:
            cmd += ["-f", docker_file]
            input = None
        cmd += ["."]

    print_cmd(cmd, input=input)
    if not dry_run:
        subprocess.run(cmd, cwd=cwd, check=True, input=input)


class SubjectDockerImage(DockerImage):
    apt_packages: List[str] = []

    def __init__(self, subject: str, traits: Traits):
        self.subject = subject
        self.traits = traits

    @property
    def name(self) -> str:
        return f"{self.ROOT_IMAGE}/{self.subject}:{_traits_image_suffix(self.traits)}"

    @property
    def run_commands(self) -> List[str]:
        result = []
        if apt := self.apt_packages:
            result.append("apt -y update && apt -y install " + " ".join(apt))
        return result

    def build(self, dry_run: bool):
        base_image = BuildDockerImage(self.traits).name
        content = [f"FROM {base_image}"]
        if self.apt_packages:
            content.extend("RUN " + cmd for cmd in self.run_commands)
        _build_docker_image(
            self.traits.isa,
            image_name=self.name,
            content="\n".join(content).encode(),
            dry_run=dry_run,
        )

class HaskellDockerImage(SubjectDockerImage):
    apt_packages: List[str] = ["haskell-stack"]

    @property
    def run_commands(self) -> List[str]:
        return super().run_commands + ["stack upgrade"]

    def build(self, dry_run: bool):
        base_image = BuildDockerImage(self.traits).name                
        content = [f"FROM {base_image}"]
        if self.apt_packages:
            content.extend("RUN " + cmd for cmd in self.run_commands)            
        _build_docker_image(
            self.traits.isa,
            image_name=self.name,
            content="\n".join(content).encode(),
            dry_run=dry_run,
        )

class OcamlDockerImage(SubjectDockerImage):
    apt_packages: List[str] = ["opam"]

    @property
    def run_commands(self) -> List[str]:
        return ["apt-add-repository ppa:avsm/ppa"] + super().run_commands + ["install_opam", "opam init --disable-sandboxing"]

    def build(self, dry_run: bool):
        base_image = BuildDockerImage(self.traits).name        
        content = [f"FROM {base_image}"]
        if self.apt_packages:
            content.extend("RUN " + cmd for cmd in self.run_commands)
        _build_docker_image(
            self.traits.isa,
            image_name=self.name,
            content="\n".join(content).encode(),
            dry_run=dry_run,
        )

class GoDockerImage(SubjectDockerImage):
    apt_packages: List[str] = []

    @property
    def run_commands(self) -> List[str]:
        return super().run_commands + [
            "wget https://go.dev/dl/go1.19.5.linux-amd64.tar.gz",
            "rm -rf /usr/local/go",
            "tar -C /usr/local -xzf go1.19.5.linux-amd64.tar.gz",
            "echo \"export PATH=$PATH:/usr/local/go/bin\" >> /etc/profile"
        ]

    def build(self, dry_run: bool):
        base_image = BuildDockerImage(self.traits).name                
        content = [f"FROM {base_image}"]
        if self.apt_packages:
            content.extend("RUN " + cmd for cmd in self.run_commands)
        _build_docker_image(
            self.traits.isa,
            image_name=self.name,
            content="\n".join(content).encode(),
            dry_run=dry_run,
        )

