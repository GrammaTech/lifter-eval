#!/usr/bin/env python3
import argparse
from dataclasses import dataclass
from enum import Enum
import itertools
import os
import shlex
import subprocess
import sys
from typing import List, Sequence, Tuple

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
    parser.add_argument("--use-volume", help=_enum_help(UseVolume),
                        type=UseVolume)
    parser.add_argument("--results-volume",
                        help="use a separate docker volume for the results")
    parser.add_argument("--ubuntu16", action="store_true", default=False,
                        help="use Ubuntu 16 as a base image")
    parser.add_argument("--cleanup", action="store_true", default=False,
                        help="clean subject's subdirectory after each"
                             " individual binary build")
    parser.add_argument("--dry-run", action="store_true", default=False,
                        help="only print what is going to be run")
    options = parser.parse_args()

    targets, skipped = collect_targets(
        options.ubuntu16,
        options.subject, options.compiler, options.pie, options.optimize)
    ok, failed = make_targets(
        targets, 
        options.use_volume,
        options.results_volume,
        options.ubuntu16,
        options.cleanup,
        options.dry_run)
    dump_stat(ok, skipped, failed)

repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def all_subjects():
    result = []
    for f in os.listdir(os.path.join(repo_root, "subjects")):
        name, ext = os.path.splitext(f)
        if ext == ".sh":
            result.append(name)
    return result

def collect_targets(
        ubuntu16,
        subjects=None, compilers=None, pie_options=None, optimizations=None
        ) -> Tuple[List[Target], List[Target]]:
    targets = []
    skipped = []
    for args in itertools.product(
            subjects or all_subjects(),
            compilers or Compiler,
            pie_options or Pie,
            optimizations or Optimization):
        t = Target(*args) 
        (skipped if should_be_skipped(t, ubuntu16) else targets).append(t)
    
    return targets, skipped

def _enum_help(e: Enum):
    return "{%s}" % ",".join(v.value for v in e)

def make_targets(targets: Sequence[Target],
                 volume=None,
                 results_volume=None,
                 ubuntu16=False,
                 each_binary_cleanup=False,
                 dry_run=False
                 ):
    ok = []
    failed = []
    for t in targets:
        env = SubjectEnv(t.subject, t.compiler, volume, results_volume, ubuntu16,
                         dry_run)
        try:
            make_subject(t, env)
            ok.append(t)
            print("OK!")
        except Exception as x:
            failed.append(t)
            print(f"failed: {x}")
    
        if each_binary_cleanup:
            env.cleanup()
    return ok, failed

def dump_stat(ok, skipped, failed):
    format_subjects = lambda subjects: "\n".join(map(binary_name, subjects))
    if ok:
        print("successful subjects:\n" + format_subjects(ok))
    if skipped:
        print("skipped subjects:\n" + format_subjects(skipped))
    if failed:
        print("failed subjects:\n" + format_subjects(failed))
    else:
        print("All subjects are OK!")

def binary_name(t: Target, s: Strip=None):
    result = f"{t.subject}.{t.compiler.value}.{t.optimize.value}.{t.pie.value}"
    if s:
        result += f".{s.value}"
    result += ".elf"
    return result

class SubjectEnv:
    root_dir = "/lifter-eval"
    results_subdir = "results"

    def __init__(
            self, subject, compiler, volume: UseVolume, results_volume,
            ubuntu16, dry_run=False):
        root_volume = "lifter-eval" if volume == UseVolume.root else os.getcwd()
        results_dir = f"{self.root_dir}/{self.results_subdir}"
        subject_dir = f"{self.root_dir}/subjects/{subject}"
        volumes = {root_volume: self.root_dir}
        if volume == UseVolume.subject_only:
            volumes[subject] = subject_dir
        if results_volume:
            volumes[results_volume] = results_dir
        elif ubuntu16 and volume != UseVolume.root:
            volumes[os.path.join(os.getcwd(), "results-16")] = results_dir

        self.dry_run = dry_run
        self.__subject_dir = subject_dir
        self.__volumes = volumes
        self.__image = _image(compiler, ubuntu16)

    def run_cmd(self, cmd, cwd=None, capture_stdout=False):
        docker_run = ["docker", "run", "--rm", "-w", cwd or self.root_dir]
        docker_run.extend(itertools.chain(*(
                ["-v", f"{k}:{v}"] for k, v in self.__volumes.items())))
        docker_run += [self.__image] + cmd
        if self.dry_run:
            print_cmd(docker_run)
            return None
            
        return run_cmd(docker_run, capture_stdout=capture_stdout)

    def cleanup(self):
        self.run_cmd(["git", "clean", "-dfx"], cwd=self.__subject_dir)

def should_be_skipped(t: Target, ubuntu16):
    if ubuntu16:
        if t.subject in [
            "asterisk", # requires libjansson >= 2.11.
            "bitcoin",  # requires C++17 support
            "filezilla",# requires C++17 support
            "gnome-calculator", # new dependencies required (gee-0.8 found: NO found 0.18.0 but need: '>= 0.20.0')
            "libreoffice", # gcc/clang too old
            "poppler",  # gcc/clang compile errors
            "samba",    # python version >= 3.6.0 required
            "sipwitch", # gcc/clang compile errors
            "unrealircd", # libargon2 required
            ]:
            return True

        if t.compiler == Compiler.icx:
            return True
        
        if t.compiler == Compiler.clang:
            if t.subject in ["mysql"]:
                # compilation error
                return True
            if t.subject == "monero" and t.optimize != Optimization._0:
                # linking error
                return True

    if t.pie != Pie.pie:
        if t.subject in [
            "libzmq",
            "lighttpd",
            "memcached",
            "openssh",
            "poppler", # .so
            "redis"
            ]:
            return True

    default_compiler_pie = [(Compiler.gcc, Pie.pie),
                            (Compiler.clang, Pie.nopie),
                            (Compiler.icx, Pie.nopie)]
    if (t.compiler, t.pie) not in default_compiler_pie:
        if t.subject in ["libreoffice"]:
            # cannot specify pie options but still possible to get binary with
            # compiler's default pie
            return True

    if t.compiler == Compiler.gcc:
        if t.optimize == Optimization._1 and t.subject == "libreoffice":
            # linking error
            return True
        if t.optimize == Optimization._2 and t.subject == "hello":
            # the same as O3
            return True
        if t.optimize == Optimization.fast and t.subject == "qmail":
            # the same as O3
            return True

    if t.compiler == Compiler.clang:
        if t.subject in ["bind"]: # clang compiler error
            return True
        if t.subject == "hello"\
                and t.optimize in [Optimization._1, Optimization._2]:
            # the same as O3
            return True
        if t.optimize == Optimization.fast and t.subject == "qmail":
            # the same as O3
            return True

    if t.compiler == Compiler.icx:
        if t.subject in [
            "mysql",        #error __FAST_MATH__ defined, refusing to compile
            "libreoffice"   # compilation error
            ]:
            return True

        if t.subject == "hello"\
                and t.optimize in [Optimization._1, Optimization._2]:
            # the same as O3
            return True

        if t.optimize not in [Optimization._0, Optimization._1]:
            if t.subject in ["bitcoin"]:
                # link errors
                return True

        if t.optimize == Optimization.fast\
                and t.subject in ["dnsmasq", "nginx", "qmail", "openssh", "pks",
                                  "sendmail", "zip"]:
            # the same as O3
            return True

    if t.subject == "gnome-calculator"\
            and (t.compiler != Compiler.gcc or t.pie != Pie.pie):
        return True

    if t.optimize == Optimization.fast and t.subject == "mysql":
        # extra/duktape/duktape-2.6.0/src/duk_config.h:2893:2: error: #error __FAST_MATH__ defined, refusing to compile
        return True

    return False

def make_subject(target: Target, env: SubjectEnv):
    result_bin = f"{env.results_subdir}/" + binary_name(target)

    make_cmd = ["make", f"{env.results_subdir}/{binary_name(target)}.func"]
    if target.compiler == Compiler.icx:
        make_cmd = as_bash_args([". /opt/intel/oneapi/setvars.sh",
                                 " ".join(map(shlex.quote, make_cmd))])
    env.run_cmd(make_cmd)
    if env.dry_run:
        return

    print(f"checking if the result actually {target.pie.value}...")
    pie_result = _check_pie(env, result_bin)
    if pie_result != target.pie:
        raise Exception(f"unexpected pie: {pie_result.value}")

def _image(compiler=None, ubuntu16=False):
    result = "registry.gitlab.com/metis/lifter-eval"
    if compiler == Compiler.icx:
        result += "/icx"
    if ubuntu16:
        result += ":16"
    return result

def _check_pie(env: SubjectEnv, result_bin):
    output = env.run_cmd(["file", result_bin], capture_stdout=True)
    map = {Pie.nopie: "executable", Pie.pie: "shared object"}
    for k, v in map.items():
        expect = f"ELF 64-bit LSB {v}, x86-64"
        if expect.encode() in output:
            return k
    raise Exception("unexpected pie-checking output:\n" + output.decode())

def print_cmd(cmd):
    print(" ".join(map(shlex.quote, cmd)))

def run_cmd(cmd, cwd=None, env=None, capture_stdout=False):
    print_cmd(cmd)
    sys.stdout.flush()

    f = subprocess.check_output if capture_stdout else subprocess.check_call
    return f(cmd, cwd=cwd, env=env)

def as_bash_args(cmds):
    return ["bash", "-x", "-c", " && ".join(cmds)]

if __name__ == "__main__":
    main()
