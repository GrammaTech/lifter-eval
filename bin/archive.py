#!/usr/bin/env python3
import argparse
import glob
import os
import sys
from datetime import date
from enum import Enum
from itertools import chain
from pathlib import Path
from subprocess import PIPE, Popen
from typing import Type

sys.path.append(str(Path(__file__).absolute().parent.parent / "src"))
from lifter_eval.cli import enum_help
from lifter_eval.parallelize import print_cmd
from lifter_eval.target import ISA, OS, Strip


def _enum_option_kw(type: Type[Enum]):
    return dict(default=type, nargs="*", help=enum_help(type), type=type)


def _parse_args():
    opts = argparse.ArgumentParser(description="Archive to a tarball")
    opts.add_argument("--isa", **_enum_option_kw(ISA))
    opts.add_argument("--os", **_enum_option_kw(OS))
    opts.add_argument(
        "--from-dir", default="results", help="from directory ('%(default)s')"
    )
    opts.add_argument(
        "--to-dir",
        default="/u4/TARBALLS/lifter-eval",
        help="to directory ('%(default)s')",
    )
    opts.add_argument(
        "tool",
        nargs="?",
        help="Tool results to archive (e.g. 'ddisasm'). If not specified "
        "then archive the original binaries",
    )
    return opts.parse_args()


def archive(opts):
    for isa in opts.isa:
        for os in opts.os:
            _archive_isa_os(isa, os, opts)


def _archive_isa_os(isa: ISA, os_: OS, opts):
    if opts.tool:
        patterns = [f"{isa.value}.{os_.value}.*.{opts.tool}.*"]
    else:
        patterns = [f"{isa.value}.{os_.value}.*.{strip.value}.elf*" for strip in Strip]
        patterns += [f"{isa.value}.{os_.value}.*.deps"]
        if isa == ISA.x64 and os == OS.ubuntu20:
            patterns += [
                f"{d}/**/*"
                for d in [
                    "chromium.clang.Ostar.pie.nostrip",
                    "firefox.gcc.Ostar.nopie.nostrip",
                ]
            ]

    patterns = [os.path.join(opts.from_dir, p) for p in patterns]
    archive_path = os.path.join(
        opts.to_dir, _arch_name(isa, os_, opts.tool, date.today())
    )
    print(f"archiving to {archive_path}: " + " ".join(patterns))
    files = list(chain(*(glob.glob(p) for p in patterns)))
    if len(files) == 0:
        raise Exception(f"cannot find any files to archive")

    _archive_files(isa, files, archive_path)
    _update_current_link(isa, os_, opts.tool, archive_path)


def _archive_files(isa, files, archive):
    with open(archive, "wb") as tar_xz:
        with _run_tar(files) as tar, _run_xz(isa, tar.stdout, tar_xz) as xz:
            _wait_for_exit_code(tar, "tar")
            _wait_for_exit_code(xz, "xz")


def _arch_name(isa: ISA, os_: OS, tool, timestamp=None):
    result = f"results.{isa.value}.{os_.value}"
    if tool:
        result += f".{tool}"
    if timestamp:
        result += f".{timestamp}"
    return result + ".tar.xz"


def _update_current_link(isa: ISA, os_: OS, tool, archive):
    link = os.path.join(os.path.dirname(archive), _arch_name(isa, os_, tool))
    if os.path.islink(link):
        print(f"the link already exists, updating it: {link}")
        os.unlink(link)

    print(f"link {archive} -> {link}")
    os.symlink(os.path.basename(archive), link)


def _wait_for_exit_code(proc, desc):
    exit_code = proc.wait()
    if exit_code:
        raise Exception(f"{desc} exited with non-zero exit code: {exit_code}")


def _run_tar(files):
    tar_common_args = ["tar", "-cvf", "-"]
    print_cmd(tar_common_args + [f"<{len(files)} files>"])
    return Popen(tar_common_args + files, stdout=PIPE)


def _run_xz(isa: ISA, input, output):
    args = ["xz", "-T0"]
    if isa in [ISA.x64, ISA.x86]:
        args += ["--x86", "--lzma2"]
    elif isa in [ISA.arm64, ISA.arm]:
        args += ["--arm", "--lzma2"]
    print_cmd(args)
    return Popen(args, stdin=input, stdout=output)


if __name__ == "__main__":
    opts = _parse_args()
    archive(opts)
    print("OK!")
