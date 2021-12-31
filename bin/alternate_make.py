#!/usr/bin/env python3
import argparse
from dataclasses import dataclass
from enum import Enum
import itertools
import os
import shlex
import subprocess
import sys
from typing import List, Sequence, Tuple, Union

class Platform(Enum):
    ubuntu16_x64 = "ubuntu16/x64"
    ubuntu20_x64 = "ubuntu20/x64"
    ubuntu20_arm64 = "ubuntu20/arm64"

def results_subdir(platform: Platform):
    return {platform.ubuntu16_x64: "results-16",
            platform.ubuntu20_x64: "results",
            platform.ubuntu20_arm64: "results-arm64"}[platform]
            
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

class LLVMObfuscation(Enum):
    fla = "fla"
    sub = "sub"
    bcf = "bcf"

class Strip(Enum):
    strip = "strip"
    nostrip = "nostrip"

@dataclass
class Target:
    subject: str
    compiler: Compiler
    pie: Pie
    flags: Union[Optimization, LLVMObfuscation]

class UseVolume(Enum):
    root = "root"
    subject_only = "subject-only"

def main():
    parser = argparse.ArgumentParser(description="Run make")
    parser.add_argument("subject", nargs="*")
    parser.add_argument("--target-ext", nargs="+", default=[".elf.errno"],
                        help="target extension to build, default: %(default)s")
    parser.add_argument("--compiler", nargs="+",
                        help=enum_help(Compiler), type=Compiler)
    parser.add_argument("--pie", nargs="+",
                        help=enum_help(Pie), type=Pie)
    parser.add_argument("--optimize", nargs="+", default=[],
                        help=enum_help(Optimization), type=Optimization)
    parser.add_argument("--obfuscate", nargs="+", default=[],
                        help=enum_help(LLVMObfuscation), type=LLVMObfuscation)
    parser.add_argument("--use-volume", help=enum_help(UseVolume),
                        type=UseVolume)
    parser.add_argument("--results-volume",
                        help="use a separate docker volume for the results")
    parser.add_argument("--platform", action="store_true", default=False,
                        help=enum_help(Platform))
    parser.add_argument("--cleanup", action="store_true", default=False,
                        help="clean subject's subdirectory after each"
                             " individual binary build")
    parser.add_argument("--dry-run", action="store_true", default=False,
                        help="only print what is going to be run")
    options = parser.parse_args()

    targets, skipped = collect_targets(
        options.platform,
        options.subject, options.compiler, options.pie,
        options.obfuscate + options.optimize)
    ok, failed = make_targets(
        targets, 
        options.target_ext,
        options.platform,
        options.use_volume,
        options.results_volume,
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
    result.sort()
    return result

def collect_targets(
        platform: Platform,
        subjects=None, compilers=None, pie_options=None, flags=None
        ) -> Tuple[List[Target], List[Target]]:
    targets = []
    skipped = []
    for args in itertools.product(
            subjects or all_subjects(),
            compilers or Compiler,
            pie_options or Pie,
            flags or itertools.chain(Optimization, LLVMObfuscation)):
        t = Target(*args) 
        if (platform != Platform.ubuntu20_arm64 or t.compiler != Compiler.icx)\
            and (t.flags not in LLVMObfuscation\
                 or (t.compiler == Compiler.clang\
                     and platform == Platform.ubuntu20_x64)):
            if should_be_skipped(t, platform):
                res = skipped
            else:
                res = targets
            res.append(t)
    
    return targets, skipped

def enum_help(e: Enum):
    return "{%s}" % ",".join(v.value for v in e)

def make_targets(targets: Sequence[Target],
                 target_ext: List[str],
                 platform: Platform,
                 volume=None,
                 results_volume=None,
                 each_binary_cleanup=False,
                 dry_run=False
                 ):
    ok = []
    failed = []
    for t in targets:
        env = TargetEnv(t, volume, results_volume, platform, dry_run)
        try:
            make_subject(t, env, target_ext)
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

def binary_base(t: Target, s: Strip=None):
    compiler = "ollvm" if t.flags in LLVMObfuscation else t.compiler.value
    result = f"{t.subject}.{compiler}.{t.flags.value}.{t.pie.value}"
    if s:
        result += f".{s.value}"
    return result

def binary_name(t: Target, s: Strip=None):
    return binary_base(t, s) + ".elf"

class TargetEnv:
    root_dir = "/lifter-eval"
    results_subdir = "results"

    def __init__(
            self, target: Target, volume: UseVolume, results_volume,
            platform: Platform, dry_run=False):
        root_volume = "lifter-eval" if volume == UseVolume.root else os.getcwd()
        results_dir = f"{self.root_dir}/{self.results_subdir}"
        subject_dir = f"{self.root_dir}/subjects/{target.subject}"
        volumes = {root_volume: self.root_dir}
        if volume == UseVolume.subject_only:
            volumes[target.subject] = subject_dir
        if results_volume:
            volumes[results_volume] = results_dir
        elif volume != UseVolume.root:
            host_results = os.path.join(os.getcwd(), results_subdir(platform))
            volumes[host_results] = results_dir

        self.dry_run = dry_run
        self.__subject_dir = subject_dir
        self.__volumes = volumes
        self.__image = _image(target, platform)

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

so_subjects = [
    "libreoffice",
    "libzmq",
    "poppler",
]

def should_be_skipped(t: Target, platform: Platform):
    if platform == Platform.ubuntu16_x64:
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
            if t.subject == "monero" and t.flags != Optimization._0:
                # linking error
                return True
    
    elif platform == Platform.ubuntu20_arm64:
        if t.subject in [
            "snort3", # "libdnet": cannot guess build type
            ]:
            return True
        if t.subject == "libzmq"\
            and (t.compiler != Compiler.gcc or t.flags != Optimization._1):
            return True # testsuite fails

    if t.pie != Pie.pie:
        if t.subject in so_subjects + [
            "gnome-calculator",
            "lighttpd",
            "memcached",
            "openssh",
            "redis"
            ]:
            return True

    if t.compiler == Compiler.gcc:
        if t.flags == Optimization._1 and t.subject == "libreoffice":
            # linking error
            return True
        if t.flags == Optimization._2 and t.subject == "hello":
            # the same as O3
            return True
        if t.flags == Optimization.fast and t.subject == "qmail":
            # the same as O3
            return True

    if t.compiler == Compiler.clang:
        if t.subject in ["bind",  # clang compiler error
                         "gnome-calculator" # gcc only supported
                        ]:
            return True
        if t.subject == "hello":
            if ( t.flags in [Optimization._1, Optimization._2]
                or (t.flags == Optimization.s
                    and t.pie == Pie.pie
                    and platform == Platform.ubuntu16_x64)):
                # the same as O3
                return True
            if t.flags == LLVMObfuscation.sub:
                # the same as LLVMObfuscation.fla
                return True
        if t.subject == "qmail" and t.flags == Optimization.fast:
            # the same as O3
            return True

        if t.flags in LLVMObfuscation:
            if t.subject in [
                "asterisk", # "configure" error in "third-party/pjproject/source"
                "bitcoin",  # requires C++17 support
                "filezilla",# requires C++17 support
                "libreoffice",# must be at least Clang 5.0.2
                "memcached",# "libclang_rt.profile-x86_64.a" missed + "-Wno-unused-command-line-argument" needed
                "monero",   # the -fla option: may only occur zero or one times
                "poppler",  # clang compile errors
                "snort3",   # "cannot find libdnet.so.1"
                ]:            
                return True

            if t.subject == "samba" and t.pie == Pie.nopie:
                # unknown argument: '-no-pie'
                return True
            
            if t.flags == LLVMObfuscation.bcf and t.subject in [
                "anope", # hangs on compiling "anope/include/version.cpp"
                "libzmq",# hangs on compiling "src/address.cpp"
                "mosh",  # "configure" hangs on "checking whether std::shared_ptr is available..."
                "mysql", # "configure" hangs on "Performing Test protobuf_HAVE_BUILTIN_ATOMICS"
                "sipwitch", # hangs on compiling "service.cpp"
                "snort3",# hangs on compiling "fst/daq_fst.cc"
                "squid", # "configure" hangs on "checking whether linking without -latomic works..."
                ]:
                return True

    if t.compiler == Compiler.icx:
        if t.subject in [
            "mysql",        #error __FAST_MATH__ defined, refusing to compile
            "libreoffice",  # compilation error
            "gnome-calculator"  # gcc only supported
            ]:
            return True

        if t.subject == "hello"\
                and t.flags in [Optimization._1, Optimization._2]:
            # the same as O3
            return True

        if t.flags not in [Optimization._0, Optimization._1]:
            if t.subject in ["bitcoin"]:
                # link errors
                return True

        if t.flags == Optimization.fast\
                and t.subject in ["dnsmasq", "nginx", "qmail", "openssh", "pks",
                                  "sendmail", "zip"]:
            # the same as O3
            return True

    if t.flags == Optimization.fast\
            and t.subject in ["gnome-calculator", # not supported
                              "mysql" # extra/duktape/duktape-2.6.0/src/duk_config.h:2893:2: error: #error __FAST_MATH__ defined, refusing to compile
                             ]:
        return True

    return False

def make_subject(target: Target, env: TargetEnv, target_ext: List[str]):
    result_bin = f"{env.results_subdir}/" + binary_name(target)

    make_cmd = ["make"] + [f"{env.results_subdir}/{binary_base(target)}{ext}" 
                           for ext in target_ext]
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

def _image(target: Target, platform: Platform):
    result = "registry.gitlab.com/grammatech/lifter-eval"
    if target.compiler == Compiler.icx:
        result += "/icx"
    elif target.flags in LLVMObfuscation:
        result += "/ollvm"
    if platform == Platform.ubuntu16_x64:
        result += ":16"
    elif platform == Platform.ubuntu20_arm64:
        result += ":arm64"
    return result

def _check_pie(env: TargetEnv, result_bin):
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
