#!/usr/bin/env python3
from pathlib import Path

from lifter_eval.cli import parse_subject_args
from lifter_eval.subject import SubjectProperties


class Properties(SubjectProperties):
    name = "poppler"
    build_subdir = Path("build")
    binary_path_in_repo = build_subdir / "libpoppler.so.112.0.0"
    test_repo_subdir = Path("poppler_test")

    @property
    def build_dir(self) -> Path:
        return self.env.sandbox_path(self.repo_subdir / self.build_subdir)

    @property
    def build(self) -> str:
        cflags = self.env.cflags_var(exclude_pie=True)
        ldflags = self.env.ldflags_var(exclude_pie=True)
        return f"""\
mkdir -p {self.build_dir.as_posix()}
cd {self.build_dir.as_posix()}
CC={self.env.cc_var()} CXX={self.env.cxx_var()}\
    CFLAGS="{cflags}" CXXFLAGS="{cflags}" LDFLAGS="{ldflags}"\
    cmake -DTESTDATADIR={self.env.sandbox_path(self.test_repo_subdir).as_posix()}\
        -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON ..
make
"""

    @property
    def smoke_test_binary(self) -> Path:
        return self.build_dir / "test" / "perf-test"

    @property
    def smoke_test(self) -> str:
        return f"script --command '{self.smoke_test_binary.as_posix()}' /dev/stderr | grep -q pdftest"

    @property
    def evaluate(self) -> str:
        return f"""\
            cd {self.build_dir.as_posix()}
            make test
            """

    @property
    def afl_args(self) -> str:
        return str(self.smoke_test_binary)


if __name__ == "__main__":
    parse_subject_args(Properties)
