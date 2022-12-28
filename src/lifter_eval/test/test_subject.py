from pathlib import Path
from pytest import fixture, mark

from lifter_eval.subject import Env, Subject, SubjectProperties
from lifter_eval.target import ISA, OS, Compiler, LLVMObfuscation, Optimization, Pie, Strip, Traits


class TestSubject:
    @fixture
    def traits(self, isa, os, compiler, pie, flags):
        return Traits(isa, os, compiler, pie, flags)

    @fixture
    def props(self, env):
        class TestProperties(SubjectProperties):
            name = "test_subject"
            binary_path_in_repo = Path("subdir/test_binary")
            smoke_test = "binary_path_in_repo -v"
            evaluate = "make tests"

            @property
            def build(self):
                env = self.env
                return f"CC={env.cc_var()} CXX={env.cxx_var()} CFLAGS={env.cflags_var()} LDFLAGS={env.ldflags_var()} make test_subject"

        return TestProperties(env)

    @fixture
    def subject(self, props):
        return Subject(props)

    @fixture
    def results_root(self):
        return Path("/lifter-eval/results")

    @fixture
    def env(self, traits: Traits, results_root):
        return Env(traits, Path("/lifter-eval/subjects"), results_root)

    @fixture
    def binary_to_test(self, results_root):
        return Path(results_root / "path_to_test")

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu20, Compiler.clang, Pie.pie, LLVMObfuscation.fla)])
    def test_x64_ubuntu20_ollvm_pie_strip_build(self, subject: Subject, env):
        script = subject.build_script(env, Strip.strip)
        assert script == """\
set -ex
cd /lifter-eval/subjects/test_subject
git clean -dfx

CC=clang CXX=clang++ CFLAGS=-fpie -mllvm -fla LDFLAGS=-pie make test_subject
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q 'LSB shared object' || (echo 'wrong resulting pie' >&2 && false))
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q ', x86-64,' || (echo 'wrong resulting isa' >&2 && false))
strip -s /lifter-eval/subjects/test_subject/subdir/test_binary -o /lifter-eval/results/x86_64.ubuntu20.test_subject.ollvm.fla.pie.strip.elf
"""

    @mark.parametrize("traits", [Traits(ISA.arm, OS.ubuntu20, Compiler.gcc, Pie.nopie, Optimization._0)])
    def test_arm_ubuntu20_gcc_nopie_nostrip_build(self, subject: Subject, env):
        script = subject.build_script(env, Strip.nostrip)
        assert script == """\
set -ex
cd /lifter-eval/subjects/test_subject
git clean -dfx

CC=gcc CXX=g++ CFLAGS=-O0 LDFLAGS=-no-pie make test_subject
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q 'LSB executable' || (echo 'wrong resulting pie' >&2 && false))
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q ', ARM,' || (echo 'wrong resulting isa' >&2 && false))
cp /lifter-eval/subjects/test_subject/subdir/test_binary /lifter-eval/results/arm.ubuntu20.test_subject.gcc.O0.nopie.nostrip.elf
"""

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu16, Compiler.gcc)])
    def test_x64_ubuntu16_gcc_smoke(self, subject: Subject, env, binary_to_test):
        script = subject.smoke_script(env, binary_to_test)
        assert script == """\
set -ex
cp /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary
binary_path_in_repo -v
"""

    @mark.parametrize("traits", [Traits(ISA.arm64, OS.ubuntu20, Compiler.gcc)])
    def test_arm64_ubuntu20_gcc_eval(self, subject: Subject, env, binary_to_test):
        script = subject.evaluate_script(env, binary_to_test)
        assert script == """\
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
    def test_all_traits(self, subject: Subject, env, strip, binary_to_test):
        assert subject.build_script(env, strip)
        assert subject.smoke_script(env, binary_to_test)
        assert subject.evaluate_script(env, binary_to_test)
