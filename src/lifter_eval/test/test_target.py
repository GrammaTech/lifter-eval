from pathlib import Path
from pytest import fixture, mark
from lifter_eval.target import ISA, OS, BuildDockerImage, Compiler, LLVMObfuscation, Optimization, Pie, Strip, TargetEnv, Traits

class TestEnv:
    @fixture
    def docker_image(self):
        return "test_image"

    @fixture
    def sandbox_volume(self):
        return None

    @fixture
    def env(self, docker_image, sandbox_volume):
        return TargetEnv(docker_image, sandbox_volume)

    def test_make_cmd(self, env: TargetEnv, docker_image):
        assert env.make_cmd(["bash"]) == [
            "docker",
            "run",
            "--rm",
            "-i",
            "-w",
            "/lifter-eval",
            "-v",
            f"{Path.cwd()}:/lifter-eval",
            docker_image,
            "bash",
        ]

    @mark.parametrize("sandbox_volume", ["sandbox_volume"])
    def test_make_cmd_with_sandbox_volume(self, env: TargetEnv, docker_image, sandbox_volume):
        assert env.make_cmd(["bash"]) == [
            "docker",
            "run",
            "--rm",
            "-i",
            "-w",
            "/lifter-eval",
            "-v",
            f"{sandbox_volume}:/lifter-eval",
            "-v",
            f"{Path.cwd() / 'results'}:/lifter-eval/results",
            docker_image,
            "bash",
        ]

class TestBuildDockerImage:
    @fixture
    def traits(self, isa, os, compiler, pie, flags):
        return Traits(isa, os, compiler, pie, flags)

    @fixture
    def image(self, traits):
        return BuildDockerImage(traits)

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu20, Compiler.clang, flags=LLVMObfuscation.fla)])
    def test_x64_ubuntu20_ollvm_name(self, image: BuildDockerImage):
        assert image.name == "registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.ollvm"

    @mark.parametrize("traits", [Traits(ISA.arm, OS.ubuntu20, Compiler.gcc, flags=Optimization._0)])
    def test_arm_ubuntu20_gcc_name(self, image: BuildDockerImage):
        assert image.name == "registry.gitlab.com/grammatech/lifter-eval/build:arm.ubuntu20"

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu16, Compiler.gcc, flags=Optimization.fast)])
    def test_x64_ubuntu16_gcc_name(self, image: BuildDockerImage):
        assert image.name == "registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu16"

    @mark.parametrize("traits", [Traits(ISA.arm64, OS.ubuntu20, Compiler.clang, flags=Optimization._3)])
    def test_arm64_ubuntu20_clang_name(self, image: BuildDockerImage):
        assert image.name == "registry.gitlab.com/grammatech/lifter-eval/build:aarch64.ubuntu20"
