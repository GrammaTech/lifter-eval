from shlex import quote
from typing import List
from lifter_eval.target import binary_base
from lifter_eval.tool import Transform, register
from lifter_eval.traits import ISA, Pie


@register
class RewriteTransform(Transform):
    ext = ".ddisasm.rewritten"

    @property
    def use_pprinter(self) -> bool:
        """'gtirb-pprinter' can be run only in a docker container for x64/x86"""
        return self.subject.isa in [ISA.x64, ISA.x86]

    @property
    def cmd(self) -> List[str]:
        input_suffix = "gtirb" if self.use_pprinter else "S"
        input_path = self.input_path.with_suffix(input_suffix)
        output_path = input_path.with_suffix(self.ext[1:])
        posix_input = input_path.as_posix()
        posix_output = output_path.as_posix()
        if self.use_pprinter:
            return ["gtirb-pprinter", posix_input, "--binary", posix_output]
        else:
            args = ["gcc", posix_input, "-Wl,--export-dynamic", "-o", posix_output]
            if self.subject.isa == ISA.x86:
                args.append("-m32")
            if self.subject.pie == Pie.pie:
                args.append("-pie")
            else:
                args.append("-no-pie")

            args.append(f"$({extract_dependency_libs_script(posix_input)})")
            args.append(f"$({extract_runpath_flags_script(posix_input)})")
            return ["bash", "-e", "-c", quote(" ".join(args))]


def extract_dependency_libs_script(path: str):
    return f"""ldd {path} | sed 's/^\s.*=>\s//;s/(0x[a-f0-9]*)$//' | grep "^\s*/" | tr '\n' ' '"""


def extract_runpath_flags_script(path: str):
    return f"""readelf -d {path} | grep -E "RUNPATH|RPATH" | sed 's/^.*\[/-Wl,-rpath=/;s/\]$//')"""
