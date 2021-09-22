#!/usr/bin/env python3
import argparse
from dataclasses import dataclass
from enum import Enum
import itertools
import os
import shlex
import subprocess
import sys

class Pie(Enum):
    pie = "pie"
    nopie = "nopie"

class Compiler(Enum):
    gcc = "gcc"
    clang = "clang"
    icx = "icx"

class Optimization(Enum):
    _0 = "O0"
    _1 = "O1"
    _2 = "O2"
    _3 = "O3"
    s = "Os"
    fast = "Ofast"

class Strip(Enum):
    strip = "strip"
    nostrip = "nostrip"

@dataclass
class Target:
    subject: str
    compiler: Compiler
    pie: Pie
    optimize: Optimization
    strip: Strip

class UseVolume(Enum):
    root = "root"
    subject_only = "subject-only"

def main():
    parser = argparse.ArgumentParser(description="Run make")
    parser.add_argument("subject", nargs="*")
    parser.add_argument("--compiler", nargs="+",
                        help=_enum_help(Compiler), type=Compiler)
    parser.add_argument("--pie", nargs="+",
                        help=_enum_help(Pie), type=Pie)
    parser.add_argument("--optimize", nargs="+",
                        help=_enum_help(Optimization), type=Optimization)
    parser.add_argument("--strip", nargs="+",
                        help=_enum_help(Strip), type=Strip)
    parser.add_argument("--use-volume", help=_enum_help(UseVolume),
                        type=UseVolume)
    parser.add_argument("--results-volume",
                        help="use a separate docker volume for the results")
    parser.add_argument("--ubuntu16", action="store_true", default=False,
                        help="use Ubuntu 16 as a base image")
    options = parser.parse_args()

    subjects = options.subject or all_subjects()
    make_subjects(subjects,
                  options.compiler,
                  options.pie,
                  options.optimize,
                  options.strip,
                  options.use_volume,
                  options.results_volume,
                  options.ubuntu16
                  )

def all_subjects():
    result = []
    for f in os.listdir("subjects"):
        name, ext = os.path.splitext(f)
        if ext == ".sh":
            result.append(name)
    return result

def _enum_help(e: Enum):
    return "{%s}" % ",".join(v.value for v in e)

def make_subjects(subjects,
                  compilers=None,
                  pie_options=None,
                  optimizations=None,
                  strip_options=None,
                  volume=None,
                  results_volume=None,
                  ubuntu16=False
                  ):
    all = []
    fails = []
    for args in itertools.product(
                    subjects,
                    compilers or Compiler,
                    pie_options or Pie,
                    optimizations or Optimization,
                    strip_options or Strip):
        try:
            t = Target(*args)
            all.append(t)
            make_subject(t, volume, results_volume, ubuntu16)
            print("OK!")
        except Exception as x:
            fails.append(t)
            print(f"failed: {x}")

    if fails:
        print("failed subjects:\n{}".format("\n".join(map(binary_name, fails))))
    else:
        print("All subjects are OK!")

def binary_name(t: Target):
    return f"{t.subject}.{t.compiler.value}.{t.optimize.value}.{t.pie.value}"\
           f".{t.strip.value}.elf"

def make_subject(target: Target,
                 volume: UseVolume,
                 results_volume,
                 ubuntu16: bool):
    image = _image(target.compiler, ubuntu16)
    root_dir = "/gt"
    results_subdir = "results"
    root_volume = "lifter-eval" if volume == UseVolume.root else os.getcwd()
    results_dir = f"{root_dir}/{results_subdir}"
    subject_dir = f"{root_dir}/subjects/{target.subject}"
    volumes = {root_volume: root_dir}
    if volume == UseVolume.subject_only:
        volumes[target.subject] = subject_dir
    if results_volume:
        volumes[results_volume] = results_dir
    elif ubuntu16 and volume != UseVolume.root:
        volumes[os.path.join(os.getcwd(), "results-16")] = results_dir

    result_bin = f"{results_subdir}/" + binary_name(target)
    run_cmd(_docker_run_cmd(
        image,
        _make_cmd(target.compiler, result_bin + ".func"),
        cwd=root_dir,
        volumes=volumes))

    print(f"checking if the result actually {target.pie.value}...")
    check_pie_cmd = _docker_run_cmd(
        image,
        ["file", result_bin],
        cwd=root_dir,
        volumes=volumes)
    pie_result = _check_pie(check_pie_cmd)
    if pie_result != target.pie:
        raise Exception(f"unexpected pie: {pie_result}")

    # cleanup
    run_cmd(_docker_run_cmd(
        image, ["git", "clean", "-dfx"], cwd=subject_dir, volumes=volumes))

def _docker_run_cmd(image, cmd, cwd=None, volumes=None):
    args = ["docker", "run", "--rm"]
    if cwd:
        args += ["-w", cwd]
    if volumes:
        args.extend(itertools.chain(*(
            ["-v", f"{k}:{v}"] for k, v in volumes.items())))
    return args + [image] + cmd

def _make_cmd(compiler, target):
    result = ["make", target]
    if compiler == Compiler.icx:
        result = as_bash_args([". /opt/intel/oneapi/setvars.sh",
                               " ".join(map(shlex.quote, result))])
    return result

def _image(compiler=None, ubuntu16=False):
    result = "registry.gitlab.com/metis/lifter-eval"
    if compiler == Compiler.icx:
        result += "/icx"
    if ubuntu16:
        result += ":16"
    return result

def _check_pie(cmd):
    output = run_cmd(cmd, capture_stdout=True)
    map = {Pie.nopie: "executable", Pie.pie: "shared object"}
    for k, v in map.items():
        expect = f"ELF 64-bit LSB {v}, x86-64"
        if expect.encode() in output:
            return k
    raise Exception("unexpected pie-checking output:\n" + output.decode())

def run_cmd(cmd, cwd=None, env=None, capture_stdout=False):
    print(" ".join(map(shlex.quote, cmd)))
    sys.stdout.flush()

    f = subprocess.check_output if capture_stdout else subprocess.check_call
    return f(cmd, cwd=cwd, env=env)

def as_bash_args(cmds):
    return ["bash", "-x", "-c", " && ".join(cmds)]

if __name__ == "__main__":
    main()
