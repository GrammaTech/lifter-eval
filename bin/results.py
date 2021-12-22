#!/usr/bin/env python3
import argparse
from enum import Enum
import os
import sys
from typing import List, Tuple

from alternate_make import (
    all_subjects, binary_base, collect_targets, enum_help,
    LLVMObfuscation, Pie, Strip, Target)

class OS(Enum):
    ubuntu16 = "ubuntu16"
    ubuntu20 = "ubuntu20"

class Colors:
    RED = '\033[31m'
    GREEN = '\033[32m'
    ENDC = '\033[m'
    
def stat(target_ext, opts):
    sum_ok, sum_fail = 0, 0
    for s in all_subjects():
        for t in target_ext:
            ok, fail = subject_stat(s, t, opts)
            print(s)
            if ok:
                print(f"{Colors.GREEN}OK:  "\
                      f"{len(ok):<{2}} {agg(ok)}{Colors.ENDC}")
            if fail:
                print(f"{Colors.RED}ERR: "\
                      f"{len(fail):<{2}} {agg(fail)}{Colors.ENDC}")
            sum_ok += len(ok)
            sum_fail += len(fail)
            print()

    rate = float(sum_ok) / (sum_ok + sum_fail) * 100
    print(f"success rate: {rate:.2f}%")
    print(f"OK/ERR: {Colors.GREEN}{sum_ok}/{Colors.RED}{sum_fail}{Colors.ENDC}")

def check(t: Target, s: Strip, ext: str, os_: OS):
    fname = binary_base(t, s) + ext
    results_dir = {OS.ubuntu16: "results-16", OS.ubuntu20: "results"}[os_]
    path = os.path.join(results_dir, fname)
    return os.path.exists(path) and check_content(path)

def check_content(path):
    ext = os.path.splitext(path)[1]
    if ext != ".errno":
        return True
    with open(path) as f:
        exit_code = int(f.read())
    return exit_code == 0

def subject_stat(subject, target_ext, opts):
    ok, fail = [], []
    for os in opts.os or OS:
        targets, _ = collect_targets(os == OS.ubuntu16, subjects=[subject])
        for t in filter(lambda t: t.pie != opts.ignore_pie\
                            and t.flags not in opts.ignore_obfuscate, targets):
            for s in filter(lambda s: s != opts.ignore_strip, Strip):
                (ok if check(t, s, target_ext, os) else fail).append((t, s, os))
    return ok, fail

def agg(targets: List[Tuple[Target, Strip, OS]]):
    if len(targets) == 0:
        return "-"

    compiler = set()
    flags = set()
    pie = set()
    strip = set()
    os_set = set()
    for t, s, os in targets:
        compiler.add(t.compiler.value)
        flags.add(t.flags.value)
        pie.add(t.pie.value)
        strip.add(s.value)
        os_set.add(os.value)

    def sort(s):
        result = list(s)
        result.sort()
        return result

    return ".".join(["{" + ",".join(sort(x)) + "}" 
                     for x in [compiler, flags, pie, strip, os_set]])

class Transform:
    def __init__(self, ext, dependency: "Transform"=None, can_run=None):
        self.ext = ext
        self.__dependency = dependency
        self.__can_run = can_run

    def can_run(self, t: Target, s: Strip, os: OS):
        dep = self.__dependency
        return (dep is None or check(t, s, dep.ext, os))\
            and (self.__can_run is None or self.__can_run(t, s, os))

def csv(transforms: List[Transform], os_list, add_record):
    columns = ["binary", "compiler", "flags", "pie", "strip", "os"]\
            + [t.ext for t in transforms]
    add_record(columns)
    for s in all_subjects():
        subject_csv(s, transforms, os_list, add_record)

def subject_csv(subject, transforms: List[Transform], os_list, add_record):
    for os in os_list:
        targets, _ = collect_targets(os == OS.ubuntu16, subjects=[subject])
        for t in targets:
            for strip in Strip:
                record = [t.subject, t.compiler.value, t.flags.value,
                          t.pie.value, strip.value, os.value]
                for trans in transforms:
                    if not trans.can_run(t, strip, os):
                        status = "-"
                    else:
                        status = "OK" if check(t, strip, trans.ext, os)\
                            else "ERR"
                    record.append(status)
                add_record(record)

def parse_cmd_line():
    parser = argparse.ArgumentParser(description="Collect results")
    parser.add_argument("--csv", action="store_true", help="generate CSV")
    parser.add_argument("--os", type=OS, nargs="+", default=[],
                        help=enum_help(OS))
    parser.add_argument("--ignore-pie", help=enum_help(Pie), type=Pie)
    parser.add_argument("--ignore-strip", help=enum_help(Strip), type=Strip)
    parser.add_argument("--ignore-obfuscate", nargs="+", default=[],
                        help=enum_help(LLVMObfuscation), type=LLVMObfuscation)
    parser.add_argument("target_ext", nargs="*", type=str,
                        help="target extension(s)")
    return parser.parse_args()

def transform_chain(base, exts, common_dependency):
    result = []
    dependency = common_dependency
    for ext in exts:
        prefix = f".{base}" if base else ""
        t = Transform(f"{prefix}.{ext}", dependency)
        result.append(t)
        dependency = t
    return result

def transform_chains(base, chains, common_dependency=None):
    result = [common_dependency] if common_dependency else []
    for c in chains:
        result.extend(transform_chain(base, c, common_dependency))
    return result

def default_transforms():
    ddisasm_transforms = transform_chains(
        "ddisasm", [["S", "rewritten", "rewritten.errno"],
                    ["att.S", "afl", "afl.errno"]])

    egalito_transforms = transform_chains(
        "egalito", [["rewritten", "rewritten.errno"],
                    ["afl"]])

    mctoll_transforms = transform_chains(
        "mctoll", [["rewritten", "rewritten.errno"],
                ["afl", "afl.errno"]],
        Transform(".mctoll.ll"))

    def multiverse_can_run(t: Target, s: Strip, os: OS):
        return os == OS.ubuntu16

    multiverse_transforms = transform_chains(
        "multiverse", [["rewritten.errno"]],
        Transform(".multiverse.rewritten", can_run=multiverse_can_run))

    def retrowrite_can_run(t: Target, s: Strip, os: OS):
        return t.pie != Pie.nopie and s != Strip.strip
    
    retrowrite_transforms = transform_chains(
        "retrowrite", [["rewritten", "rewritten.errno"],
                    ["afl", "afl.errno"]],
        Transform(".retrowrite.S", can_run=retrowrite_can_run))

    def uroboros_can_run(t: Target, s: Strip, os: OS):
        return t.pie != Pie.pie
    
    uroboros_transforms = transform_chains(
        "uroboros", [["rewritten", "rewritten.errno"],
                    ["afl", "afl.errno"]],
        Transform(".uroboros.S", can_run=uroboros_can_run))

    zipr_transforms = transform_chains("zipr", [["rewritten", "rewritten.errno"]])\
                    + transform_chains("", [["zafl", "zafl.errno"]])

    result = ddisasm_transforms + egalito_transforms + mctoll_transforms\
           + multiverse_transforms + retrowrite_transforms\
           + uroboros_transforms + zipr_transforms
    return result

if __name__ == "__main__":
    opts = parse_cmd_line()
    if opts.csv:
        add_record = lambda r: sys.stdout.write(",".join(r) + "\n")
        if opts.target_ext:
            transforms = [Transform(t) for t in opts.target_ext]
        else:
            transforms = default_transforms()
        csv(transforms, opts.os or OS, add_record)
    else:
        stat(opts.target_ext, opts)
