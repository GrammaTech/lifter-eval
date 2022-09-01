from dataclasses import dataclass
from enum import Enum
from typing import Union


class ISA(Enum):
    x64 = "x86_64"
    x86 = "x86"
    arm64 = "aarch64"
    arm = "arm"


class OS(Enum):
    ubuntu16 = "ubuntu16"
    ubuntu20 = "ubuntu20"


class Pie(Enum):
    pie = "pie"
    nopie = "nopie"


class Compiler(Enum):
    gcc = "gcc"
    clang = "clang"
    icx = "icx"
    ghc = "ghc"
    ocaml = "ocaml"
    go = "go"
    gfortran = "gfortran"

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
    nostrip = "nostrip"
    strip = "strip"


@dataclass
class Traits:
    isa: ISA = ISA.x64
    os: OS = OS.ubuntu20
    compiler: Compiler = Compiler.gcc
    pie: Pie = Pie.nopie
    flags: Union[Optimization, LLVMObfuscation] = Optimization._0
