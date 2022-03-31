#!/usr/bin/env python3
import argparse
import itertools
import os
import sys
from typing import List

from alternate_make import (
    add_target_options, binary_base, collect_targets, CollectionSpec,
    ISA, OS, Pie, Strip, Target, TargetEnv)

class Colors:
    RED = '\033[31m'
    GREEN = '\033[32m'
    ENDC = '\033[m'

def summary(subjects, target_exts, spec: CollectionSpec):
    def format_target(isa: ISA, os: OS, target_ext: str):
        return f"{isa.value}.{os.value}{target_ext}"

    isa_os_targets = list(itertools.product(spec.isas, spec.os_list, target_exts))
    padding = max(len(format_target(*x)) for x in isa_os_targets)

    def add_row(transform, rate, fail):
        print(f"| {str.ljust(transform, padding)} | {rate:<{7}} | {fail:<{9}}|")

    add_row("transform", "rate", "failures")
    add_row("---", "---", "---")
    for isa, os, t in isa_os_targets:
        isa_os_spec = CollectionSpec(
            [isa], [os],
            spec.compilers, spec.pie_options, spec.optimizations,
            spec.obfuscations, spec.strip_options)
        ok, fail = subject_stat(subjects, t, isa_os_spec)
        rate = len(ok) * 100 / (len(ok) + len(fail))
        add_row(format_target(isa, os, t), f"{rate:.2f}%", len(fail))

def stat(subjects, target_exts, spec: CollectionSpec=None):
    sum_ok, sum_fail = 0, 0
    for s in subjects:
        for t in target_exts:
            ok, fail = subject_stat([s], t, spec)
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

def check(t: Target, ext: str):
    fname = binary_base(t) + ext
    path = os.path.join(TargetEnv.results_subdir, fname)
    return os.path.exists(path) and check_content(path)

def check_content(path):
    ext = os.path.splitext(path)[1]
    if ext not in [".errno", ".func"]:
        return True
    with open(path) as f:
        exit_code = int(f.read())
    return exit_code == 0

def subject_stat(subjects, target_ext, spec: CollectionSpec=None):
    ok, fail = [], []
    targets, _ = collect_targets(subjects, spec)
    for t in targets:
        res = ok if check(t, target_ext) else fail
        res.append(t)
    return ok, fail

def agg(targets: List[Target]):
    if len(targets) == 0:
        return "-"

    isas = set()
    os_set = set()
    compiler = set()
    flags = set()
    pie = set()
    strip = set()
    for t in targets:
        isas.add(t.isa.value)
        os_set.add(t.os.value)
        compiler.add(t.compiler.value)
        flags.add(t.flags.value)
        pie.add(t.pie.value)
        strip.add(t.strip.value)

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

    def can_run(self, t: Target):
        dep = self.__dependency
        return (dep is None or check(t, dep.ext))\
            and (self.__can_run is None or self.__can_run(t))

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
        record = [t.isa.value, t.os.value, t.subject, t.compiler.value,
                  t.flags.value, t.pie.value, t.strip.value]
        for trans in transforms:
            if not trans.can_run(t):
                status = "-"
            else:
                status = "OK" if check(t, trans.ext) else "ERR"
            record.append(status)
        add_record(record)

def parse_cmd_line(args=None):
    parser = argparse.ArgumentParser(description="Collect results")
    parser.add_argument("--csv", action="store_true", help="generate CSV")
    parser.add_argument("--isa-os-summary", action="store_true",
                        help="summary per ISA/OS")
    add_target_options(parser)                        
    result = parser.parse_args(args)
    if result.isa_os_summary and result.csv:
        parser.error('"--isa-os-summary" cannot be combined with "--csv".')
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

    def multiverse_can_run(t: Target):
        return t.isa == ISA.x64 and t.os == OS.ubuntu16

    multiverse_transforms = transform_chains(
        "multiverse", [["rewritten.errno"]],
        Transform(".multiverse.rewritten", can_run=multiverse_can_run))

    def retrowrite_can_run(t: Target):
        return t.pie != Pie.nopie and t.strip != Strip.strip

    retrowrite_transforms = transform_chains(
        "retrowrite", [["rewritten", "rewritten.errno"],
                    ["afl", "afl.errno"]],
        Transform(".retrowrite.S", can_run=retrowrite_can_run))

    def uroboros_can_run(t: Target):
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
        opts.optimize, opts.obfuscate, opts.strip)
    if opts.csv:
        csv(opts.subject, opts.target_ext, spec)
    elif opts.isa_os_summary:
        summary(opts.subject, opts.target_ext, spec)
    else:
        stat(opts.subject, opts.target_ext, spec)
