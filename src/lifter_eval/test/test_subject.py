from pathlib import Path
from pytest import fixture, mark

from lifter_eval.subject import Env, Subject, SubjectProperties
from lifter_eval.target import ISA, OS, REPO_ROOT, Compiler, LLVMObfuscation, Optimization, Pie, Strip, TargetEnv, Traits


class TestSubject:
    @fixture
    def traits(self, isa, os, compiler, pie, flags):
        return Traits(isa, os, compiler, pie, flags)

    @fixture
    def props(self, traits):
        class TestProperties(SubjectProperties):
            name = "test_subject"
            binary_path_in_repo = "subdir/test_binary"
            build = "make test_subject"
            smoke_test = "binary_path_in_repo -v"
            evaluate = "make tests"

        return TestProperties(Env(traits))

    @fixture
    def subject(self, props):
        return Subject(props)

    @fixture
    def target_env(self, subject: Subject):
        return TargetEnv(subject.building_image().name)

    @fixture
    def binary_to_test(self):
        return Path(REPO_ROOT / TargetEnv.results_subdir / "path_to_test")

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu20, Compiler.clang, Pie.pie, LLVMObfuscation.fla)])
    def test_x64_ubuntu20_ollvm_pie_strip_build(self, subject: Subject, target_env):
        process = subject.build(target_env, Strip.strip)
        assert process.cmd == [
            "docker",
            "run",
            "--rm",
            "-i",
            "-w",
            "/lifter-eval",
            "-v",
            f"{Path.cwd()}:/lifter-eval",
            "registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20.ollvm",
            "bash",
        ]
        assert process.input.decode() == """\
set -ex
cd /lifter-eval/subjects/test_subject
git clean -dfx

make test_subject
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q 'LSB shared object' || (echo 'wrong resulting pie' >&2 && false))
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q ', x86-64,' || (echo 'wrong resulting isa' >&2 && false))
strip -s /lifter-eval/subjects/test_subject/subdir/test_binary -o /lifter-eval/results/x86_64.ubuntu20.test_subject.ollvm.fla.pie.strip.elf
"""

    @mark.parametrize("traits", [Traits(ISA.arm, OS.ubuntu20, Compiler.gcc, Pie.nopie, Optimization._0)])
    def test_arm_ubuntu20_gcc_nopie_nostrip_build(self, subject: Subject, target_env):
        process = subject.build(target_env, Strip.nostrip)
        assert process.cmd == [
            "docker",
            "run",
            "--rm",
            "-i",
            "-w",
            "/lifter-eval",
            "-v",
            f"{Path.cwd()}:/lifter-eval",
            "registry.gitlab.com/grammatech/lifter-eval/build:arm.ubuntu20",
            "bash",
        ]
        assert process.input.decode() == """\
set -ex
cd /lifter-eval/subjects/test_subject
git clean -dfx

make test_subject
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q 'LSB executable' || (echo 'wrong resulting pie' >&2 && false))
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q ', ARM,' || (echo 'wrong resulting isa' >&2 && false))
cp /lifter-eval/subjects/test_subject/subdir/test_binary /lifter-eval/results/arm.ubuntu20.test_subject.gcc.O0.nopie.nostrip.elf
"""

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu16, Compiler.gcc)])
    def test_x64_ubuntu16_gcc_smoke(self, subject: Subject, target_env, binary_to_test):
        process = subject.smoke(target_env, binary_to_test)
        assert process.cmd == [
            "docker",
            "run",
            "--rm",
            "-i",
            "-w",
            "/lifter-eval",
            "-v",
            f"{Path.cwd()}:/lifter-eval",
            "registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu16",
            "bash",
        ]
        assert process.input.decode() == """\
set -ex
cp /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary
binary_path_in_repo -v
"""

    @mark.parametrize("traits", [Traits(ISA.arm64, OS.ubuntu20, Compiler.gcc)])
    def test_arm64_ubuntu20_gcc_eval(self, subject: Subject, target_env, binary_to_test):
        process = subject.evaluate(target_env, binary_to_test)
        assert process.cmd == [
            "docker",
            "run",
            "--rm",
            "-i",
            "-w",
            "/lifter-eval",
            "-v",
            f"{Path.cwd()}:/lifter-eval",
            "registry.gitlab.com/grammatech/lifter-eval/build:aarch64.ubuntu20",
            "bash",
        ]
        assert process.input.decode() == """\
set -ex
cp /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary
make tests
"""

    @mark.parametrize("isa", ISA)
    @mark.parametrize("os", OS)
    @mark.parametrize("compiler", Compiler)
    @mark.parametrize("pie", Pie)
    @mark.parametrize("flags", Optimization)
    @mark.parametrize("strip", Strip)
    def test_all_traits(self, subject: Subject, target_env, strip, binary_to_test):
        build = subject.build(target_env, strip)
        assert build.input
        assert build.cmd

        smoke = subject.smoke(target_env, binary_to_test)
        assert smoke.input
        assert smoke.cmd

        eval = subject.evaluate(target_env, binary_to_test)
        assert eval.input
        assert eval.cmd
