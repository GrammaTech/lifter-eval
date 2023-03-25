from pathlib import Path
from pytest import fixture, mark
from lifter_eval.docker import DOCKER_RESULTS, DOCKER_ROOT

from lifter_eval.subject import (
    BuildProperties,
    Env,
    GoSubjectProperties,
    SmokeTestWithGrepMixin,
    Subject,
    SubjectProperties,
)
from lifter_eval.target import (
    ISA,
    OS,
    Compiler,
    LLVMObfuscation,
    Optimization,
    Pie,
    Traits,
)


class Fixture:
    @fixture
    def isa(self):
        return ISA.x64

    @fixture
    def os(self):
        return OS.ubuntu20

    @fixture
    def compiler(self):
        return Compiler.gcc

    @fixture
    def pie(self):
        return Pie.pie

    @fixture
    def flags(self):
        return Optimization._0

    @fixture
    def traits(self, isa, os, compiler, pie, flags):
        return Traits(isa, os, compiler, pie, flags)

    @fixture
    def results_root(self):
        return DOCKER_RESULTS

    @fixture
    def env(self, traits: Traits):
        return Env(traits, DOCKER_ROOT)


class TestBuildProperties(Fixture):
    @fixture
    def cleanup_exclude(self):
        return []

    @fixture
    def props(self, env, cleanup_exclude):
        class Test(BuildProperties):
            name = "test_build_props"
            cleanup_exclude_patterns = cleanup_exclude

        return Test(env)

    def test_cleanup(self, props: BuildProperties):
        assert props.cleanup == f"git -C /lifter-eval/subjects/{props.name} clean -dfx"

    @mark.parametrize("cleanup_exclude", [["test_exclude1", "test_exclude2"]])
    def test_cleanup_with_explude_patterns(self, props: BuildProperties):
        assert (
            props.cleanup
            == f"git -C /lifter-eval/subjects/{props.name} clean -dfx -e test_exclude1 -e test_exclude2"
        )


class TestGoSubjectProperties(Fixture):
    @fixture
    def props(self, env):
        class Test(GoSubjectProperties):
            name = "test_go_props"

        return Test(env)

    @mark.parametrize("pie", [Pie.pie])
    def test_pie_build(self, props: GoSubjectProperties):
        assert props.build_variables == {
            "GOMODCACHE": "/lifter-eval/subjects/test_go_props/.gocache",
            "GOFLAGS": "-buildmode=pie",
        }

    @mark.parametrize("pie", [Pie.nopie])
    def test_nopie_build(self, props: GoSubjectProperties):
        assert props.build_variables == {
            "GOMODCACHE": "/lifter-eval/subjects/test_go_props/.gocache"
        }


EXPECTED_INIT_FS_SCRIPT = """\
set -ex
git config --global --add safe.directory /lifter-eval
git config --global --add safe.directory /lifter-eval/subjects/test_subject
if git -C /lifter-eval cat-file -t HEAD:subjects/test_subject | grep tree -q; then
    git -C /lifter-eval checkout -- subjects/test_subject
else
    git -C /lifter-eval submodule update --init subjects/test_subject
fi"""

EXPECTED_CLEANUP_SCRIPT = """\
git -C /lifter-eval/subjects/test_subject clean -dfx
cd /lifter-eval/subjects/test_subject"""

EXPECTED_BUILD_FUNCTION_SCRIPT = """\
function build(){
make test_subject
}"""


def expected_file_check(pie: Pie, check_bits: int, check_arch_pattern: str):
    check_pie_pattern = "(shared object|pie)" if pie == Pie.pie else "executable"
    return f"""\
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q -E 'LSB {check_pie_pattern}' || (echo 'unexpected resulting pie' >&2 && false))
file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q 'ELF {check_bits}-bit' || (echo 'unexpected bit-size' >&2 && false)) && file /lifter-eval/subjects/test_subject/subdir/test_binary | (grep -q ', {check_arch_pattern},' || (echo 'unexpected acrchitecture' >&2 && false))
cp /lifter-eval/subjects/test_subject/subdir/test_binary /lifter-eval/results/path_to_test"""


class TestSubject(Fixture):
    @fixture
    def patch(self):
        return ""

    @fixture
    def props(self, env, patch):
        patch_property = patch

        class TestProperties(SubjectProperties):
            name = "test_subject"
            binary_path_in_repo = Path("subdir/test_binary")
            patch = patch_property
            smoke_test = "binary_path_in_repo -v"
            evaluate = "make tests"
            build = "make test_subject"

        return TestProperties(env)

    @fixture
    def subject(self, props):
        return Subject(props)

    @fixture
    def binary_to_test(self, results_root):
        return Path(results_root / "path_to_test")

    @mark.parametrize(
        "traits",
        [Traits(ISA.x64, OS.ubuntu20, Compiler.clang, Pie.pie, LLVMObfuscation.fla)],
    )
    def test_x64_ubuntu20_ollvm_pie_build(
        self, traits: Traits, subject: Subject, binary_to_test
    ):
        script = subject.build_script(binary_to_test)
        assert (
            script
            == f"""\
{EXPECTED_INIT_FS_SCRIPT}

{EXPECTED_CLEANUP_SCRIPT}
{EXPECTED_BUILD_FUNCTION_SCRIPT}
CC=clang CXX=clang++ CFLAGS='-fpie -mllvm -fla' CXXFLAGS='-fpie -mllvm -fla' LDFLAGS=-pie build
{expected_file_check(traits.pie, 64, "x86-64")}
"""
        )

    @mark.parametrize(
        "traits",
        [Traits(ISA.arm, OS.ubuntu20, Compiler.gcc, Pie.nopie, Optimization._0)],
    )
    @mark.parametrize("patch", ["apply_patch"])
    def test_arm_ubuntu20_gcc_nopie_build_with_patch(
        self, traits: Traits, subject: Subject, binary_to_test
    ):
        script = subject.build_script(binary_to_test)
        assert (
            script
            == f"""\
{EXPECTED_INIT_FS_SCRIPT}
apply_patch
{EXPECTED_CLEANUP_SCRIPT}
{EXPECTED_BUILD_FUNCTION_SCRIPT}
CC=gcc CXX=g++ CFLAGS='-fno-pie -O0' CXXFLAGS='-fno-pie -O0' LDFLAGS=-no-pie build
{expected_file_check(traits.pie, 32, "ARM")}
"""
        )

    @mark.parametrize(
        "traits",
        [Traits(ISA.x64, OS.ubuntu20, Compiler.go, Pie.nopie)],
    )
    def test_64_ubuntu20_go_nopie_build(
        self, traits: Traits, subject: Subject, binary_to_test
    ):
        script = subject.build_script(binary_to_test)
        assert (
            script
            == f"""\
{EXPECTED_INIT_FS_SCRIPT}

{EXPECTED_CLEANUP_SCRIPT}
make test_subject
{expected_file_check(traits.pie, 64, "x86-64")}
"""
        )

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu16, Compiler.gcc)])
    def test_x64_ubuntu16_gcc_smoke(self, subject: Subject, binary_to_test):
        script = subject.smoke_script(binary_to_test)
        assert (
            script
            == """\
set -ex
cp /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary
cd /lifter-eval/subjects/test_subject
set +e
binary_path_in_repo -v
test_result=$?
set -e

echo $test_result > /lifter-eval/results/path_to_test.errno
exit $test_result
"""
        )

    @mark.parametrize("traits", [Traits(ISA.arm64, OS.ubuntu20, Compiler.gcc)])
    def test_arm64_ubuntu20_gcc_eval(self, subject: Subject, binary_to_test):
        script = subject.evaluate_script(binary_to_test)
        assert (
            script
            == """\
set -ex
cp /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary
cd /lifter-eval/subjects/test_subject
set +e
rm -f /lifter-eval/results/path_to_test.timeout; /usr/bin/time -v -o /lifter-eval/results/path_to_test.time -- timeout 1h bash -c 'make tests' || (/usr/bin/test $? == 124 && echo "timed out: 1h" && echo 1h > /lifter-eval/results/path_to_test.timeout && exit 124)
test_result=$?
set -e
if ! diff -q /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary; then
    echo "the target has been modified (rebuilt?) while running the test suite" >&2 && false
fi

echo $test_result > /lifter-eval/results/path_to_test.func
exit $test_result
"""
        )

    @mark.parametrize("traits", [Traits(ISA.x64, OS.ubuntu20, Compiler.gcc)])
    def test_x64_ubuntu20_gcc_afl_fuzz(self, subject: Subject, binary_to_test):
        script = subject.afl_fuzz_script(binary_to_test)
        assert (
            script
            == """\
set -ex
cp /lifter-eval/results/path_to_test /lifter-eval/subjects/test_subject/subdir/test_binary
cd /lifter-eval/subjects/test_subject
set +e
timeout 2m tools/afl-fuzz-smoke.sh /lifter-eval/subjects/test_subject/subdir/test_binary
test_result=$?
set -e

echo $test_result > /lifter-eval/results/path_to_test.errno
exit $test_result
"""
        )

    @mark.parametrize("isa", ISA)
    @mark.parametrize("os", OS)
    @mark.parametrize("compiler", Compiler)
    @mark.parametrize("pie", Pie)
    @mark.parametrize("flags", Optimization)
    def test_all_traits(self, subject: Subject, binary_to_test):
        assert subject.build_script(binary_to_test)
        assert subject.smoke_script(binary_to_test)
        assert subject.evaluate_script(binary_to_test)


class TestProftpd(Fixture):
    @mark.parametrize("traits", [Traits()])
    def test_has_patch(self, env):
        class TestProperties(SubjectProperties):
            name = "proftpd"

        assert (
            TestProperties(env).patch
            == "git -C /lifter-eval/subjects/proftpd checkout -- . && git -C /lifter-eval/subjects/proftpd apply /lifter-eval/subjects/proftpd.patch"
        )


@mark.parametrize("traits", [Traits()])
class TestSmokeTestWithGrepMixin(Fixture):
    NAME = "test_grep"
    PATTERN = "test_pattern"
    EXPECTED_REDIRECT = (
        f">(tee /lifter-eval/subjects/{NAME}/{NAME}.smoke-test.stdout)"
        f" && grep -q '{PATTERN}' /lifter-eval/subjects/{NAME}/{NAME}.smoke-test.stdout"
    )

    @fixture
    def expected_code(self):
        return 0

    @fixture
    def stdin(self):
        return None

    @fixture
    def stderr(self):
        return False

    @fixture
    def mixin(self, env, expected_code, stdin, stderr):
        class Test(SmokeTestWithGrepMixin):
            name = self.NAME
            grep_pattern = self.PATTERN
            smoke_expected_code = expected_code
            smoke_stdin = stdin
            grep_stderr = stderr

        return Test(env)

    def test(self, mixin: SmokeTestWithGrepMixin):
        assert mixin.smoke_test == (
            "/lifter-eval/subjects/test_grep/test_grep > " + self.EXPECTED_REDIRECT
        )

    @mark.parametrize("stdin", ["test stdin"])
    def test_with_stdin(self, mixin: SmokeTestWithGrepMixin):
        assert mixin.smoke_test == (
            "/lifter-eval/subjects/test_grep/test_grep <<< 'test stdin' > "
            + self.EXPECTED_REDIRECT
        )

    @mark.parametrize("stderr", [True])
    def test_with_stderr(self, mixin: SmokeTestWithGrepMixin):
        assert mixin.smoke_test == (
            "/lifter-eval/subjects/test_grep/test_grep 2> " + self.EXPECTED_REDIRECT
        )

    @mark.parametrize("expected_code", [123])
    def test_with_expected_error_code(self, mixin: SmokeTestWithGrepMixin):
        assert mixin.smoke_test == (
            "{ /lifter-eval/subjects/test_grep/test_grep; test $? == 123; } > "
            + self.EXPECTED_REDIRECT
        )

    @mark.parametrize("stdin", ["test stdin"])
    @mark.parametrize("expected_code", [123])
    def test_with_stdin_and_expected_error_code(self, mixin: SmokeTestWithGrepMixin):
        assert mixin.smoke_test == (
            "{ /lifter-eval/subjects/test_grep/test_grep; test $? == 123; } <<< 'test stdin' > "
            + self.EXPECTED_REDIRECT
        )
