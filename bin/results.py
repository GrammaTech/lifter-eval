#!/usr/bin/env python3
import argparse
import os
from typing import List, Tuple

from alternate_make import (
    all_subjects, binary_base, collect_targets, enum_help,
    LLVMObfuscation, Pie, Strip, Target)

def stat(target_ext, opts):
    sum_ok, sum_fail = 0, 0
    for s in all_subjects():
        ok, fail = subject_stat(s, target_ext, opts)
        print(f"{s:<{17}}{len(ok):<{2}}/{len(fail):>{2}} [{agg(ok)}/{agg(fail)}]")
        sum_ok += len(ok)
        sum_fail += len(fail)

    print(f"summary: {sum_ok}/{sum_fail}")

def subject_stat(subject, target_ext, opts):
    ok, fail = [], []
    targets, _ = collect_targets(opts.ubuntu16, subjects=[subject])
    for t in filter(lambda t: t.pie != opts.ignore_pie\
                          and t.flags not in opts.ignore_obfuscate, targets):
        for s in filter(lambda s: s != opts.ignore_strip, Strip):
            fname = binary_base(t, s) + target_ext
            path = os.path.join("results", fname)
            (ok if os.path.exists(path) else fail).append((t, s))
    return ok, fail

def agg(targets: List[Tuple[Target, Strip]]):
    if len(targets) == 0:
        return "-"

    compiler = set()
    flags = set()
    pie = set()
    strip = set()
    for t, s in targets:
        compiler.add(t.compiler.value)
        flags.add(t.flags.value)
        pie.add(t.pie.value)
        strip.add(s.value)

    def sort(s):
        result = list(s)
        result.sort()
        return result

    return ".".join(["|".join(sort(x)) for x in [compiler, flags, pie, strip]])

def parse_cmd_line():
    parser = argparse.ArgumentParser(description="Collect results")
    parser.add_argument("--ubuntu16", action="store_true", default=False,
                        help="use Ubuntu 16 targets")
    parser.add_argument("--ignore-pie", help=enum_help(Pie), type=Pie)
    parser.add_argument("--ignore-strip", help=enum_help(Strip), type=Strip)
    parser.add_argument("--ignore-obfuscate", nargs="+", default=[],
                        help=enum_help(LLVMObfuscation), type=LLVMObfuscation)
    parser.add_argument("target_ext", help="target extension")
    return parser.parse_args()

if __name__ == "__main__":
    opts = parse_cmd_line()
    stat(opts.target_ext, opts)
