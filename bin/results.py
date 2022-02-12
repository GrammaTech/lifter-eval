#!/usr/bin/env python3
import argparse
import os
import sys
from typing import List, Tuple

from alternate_make import (
    all_subjects, binary_base,
    collect_targets, CollectionSpec,
    Compiler, enum_help, ISA, LLVMObfuscation, Optimization, OS, Pie, Strip,
    Target, TargetEnv)

class Colors:
    RED = '\033[31m'
    GREEN = '\033[32m'
    ENDC = '\033[m'

def stat(subjects, target_exts, spec: CollectionSpec=None, ignore_strip=None):
    sum_ok, sum_fail = 0, 0
    for s in subjects:
        for t in target_exts:
            ok, fail = subject_stat(s, t, spec, ignore_strip)
            print(f"{s}{t}")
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

def check(t: Target, s: Strip, ext: str):
    fname = binary_base(t, s) + ext
    path = os.path.join(TargetEnv.results_subdir, fname)
    return os.path.exists(path) and check_content(path)

def check_content(path):
    ext = os.path.splitext(path)[1]
    if ext not in [".errno", ".func"]:
        return True
    with open(path) as f:
        exit_code = int(f.read())
    return exit_code == 0

def subject_stat(subject, target_ext,
                 spec: CollectionSpec=None, ignore_strip=None):
    ok, fail = [], []
    targets, _ = collect_targets([subject], spec)
    for t in targets:
        for s in filter(lambda s: s != ignore_strip, Strip):
            res = ok if check(t, s, target_ext) else fail
            res.append((t, s))
    return ok, fail

def agg(targets: List[Tuple[Target, Strip]]):
    if len(targets) == 0:
        return "-"

    isas = set()
    os_set = set()
    compiler = set()
    flags = set()
    pie = set()
    strip = set()
    for t, s in targets:
        isas.add(t.isa.value)
        os_set.add(t.os.value)
        compiler.add(t.compiler.value)
        flags.add(t.flags.value)
        pie.add(t.pie.value)
        strip.add(s.value)

    def sort(s):
        result = list(s)
        result.sort()
        return result

    return ".".join(["{" + ",".join(sort(x)) + "}"
                     for x in [isas, os_set, compiler, flags, pie, strip]])

class Transform:
    def __init__(self, ext, dependency: "Transform"=None, can_run=None):
        self.ext = ext
        self.__dependency = dependency
        self.__can_run = can_run

    def can_run(self, t: Target, s: Strip):
        dep = self.__dependency
        return (dep is None or check(t, s, dep.ext))\
            and (self.__can_run is None or self.__can_run(t, s))

def csv(subjects, target_ext=None, spec: CollectionSpec=None):
    add_record = lambda r: sys.stdout.write(",".join(r) + "\n")
    if target_ext:
        transforms = [Transform(t) for t in target_ext]
    else:
        transforms = default_transforms()
    
    columns = ["isa", "os", "binary", "compiler", "flags", "pie", "strip"]\
            + [t.ext for t in transforms]
    add_record(columns)
    for s in subjects:
        subject_csv(s, transforms, add_record, spec)

def subject_csv(subject, transforms: List[Transform], add_record,
                spec: CollectionSpec=None):
    targets, _ = collect_targets([subject], spec)
    for t in targets:
        for strip in Strip:
            record = [t.isa.value, t.os.value, t.subject, t.compiler.value,
                      t.flags.value, t.pie.value, strip.value]
            for trans in transforms:
                if not trans.can_run(t, strip):
                    status = "-"
                else:
                    status = "OK" if check(t, strip, trans.ext) else "ERR"
                record.append(status)
            add_record(record)

def parse_cmd_line(args=None):
    parser = argparse.ArgumentParser(description="Collect results")
    parser.add_argument("--csv", action="store_true", help="generate CSV")
    parser.add_argument("--isa", type=ISA, nargs="+", default=[],
                        help=enum_help(ISA))
    parser.add_argument("--os", type=OS, nargs="+", default=[],
                        help=enum_help(OS))
    parser.add_argument("--compiler", type=Compiler, nargs="+", default=[],
                        help=enum_help(Compiler))
    parser.add_argument("--subject", nargs="+", default=all_subjects(),
                        help="Collect results for the specified subject(s) only"
                             ". Default: %(default)s"
                        )
    parser.add_argument("--pie", type=Pie, nargs="+", help=enum_help(Pie))
    parser.add_argument("--optimize", nargs="+", default=[],
                        help=enum_help(Optimization), type=Optimization)
    parser.add_argument("--obfuscate", nargs="+", default=[],
                        help=enum_help(LLVMObfuscation), type=LLVMObfuscation)
    parser.add_argument("--ignore-strip", help=enum_help(Strip), type=Strip)
    parser.add_argument("target_ext", nargs="*", type=str,
                        help="target extension(s)")
    result = parser.parse_args(args)
    if len(result.target_ext) == 0 and not result.csv:
        parser.error('"target_ext" is required when --csv is not set.')
    return result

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

    def multiverse_can_run(t: Target, s: Strip):
        return t.isa == ISA.x64 and t.os == OS.ubuntu16

    multiverse_transforms = transform_chains(
        "multiverse", [["rewritten.errno"]],
        Transform(".multiverse.rewritten", can_run=multiverse_can_run))

    def retrowrite_can_run(t: Target, s: Strip):
        return t.pie != Pie.nopie and s != Strip.strip

    retrowrite_transforms = transform_chains(
        "retrowrite", [["rewritten", "rewritten.errno"],
                    ["afl", "afl.errno"]],
        Transform(".retrowrite.S", can_run=retrowrite_can_run))

    def uroboros_can_run(t: Target, s: Strip):
        return t.pie != Pie.pie

    uroboros_transforms = transform_chains(
        "uroboros", [["rewritten", "rewritten.errno"],
                    ["afl", "afl.errno"]],
        Transform(".uroboros.S", can_run=uroboros_can_run))

    zipr_transforms = transform_chains("zipr", [["rewritten", "rewritten.errno"],
                                                ["afl", "afl.errno"]])

    result = ddisasm_transforms + egalito_transforms + mctoll_transforms\
           + multiverse_transforms + retrowrite_transforms\
           + uroboros_transforms + zipr_transforms
    return result

if __name__ == "__main__":
    opts = parse_cmd_line()
    spec = CollectionSpec(
        opts.isa, opts.os, opts.compiler, opts.pie,
        opts.optimize, opts.obfuscate)
    if opts.csv:
        csv(opts.subject, opts.target_ext, spec)
    else:
        stat(opts.subject, opts.target_ext, spec, opts.ignore_strip)
