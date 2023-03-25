from collections import defaultdict
import itertools
from typing import Iterable, List, Optional, Sequence, Tuple, Union

from .docker import (
    DOCKER_RESULTS,
    DOCKER_ROOT,
    HOST_RESULTS,
    HOST_ROOT,
    ICX_IMAGE_SUFFIX,
    DockerImage,
    DockerOptions,
    Runner,
    sandbox_volume,
)
from .subject import (
    BINARY_EXT,
    FUNCTIONAL_TEST_EXT,
    SMOKE_TEST_EXT,
    SO_SUBJECTS,
    make_properties,
    try_load_properties,
)
from .traits import ISA, OS, Compiler, LLVMObfuscation, Optimization, Pie, Strip, Traits


class Target:
    def __init__(self, subject: str, traits=Traits(), strip: Strip = Strip.nostrip):
        self.isa = traits.isa
        self.os = traits.os
        self.compiler = traits.compiler
        self.pie = traits.pie
        self.flags = traits.flags
        self.subject = subject
        self.strip = strip


def target_traits(t: Target):
    return Traits(t.isa, t.os, t.compiler, t.pie, t.flags)


MakeTargetT = Tuple[Target, str]


class CollectionSpec:
    def __init__(
        self,
        isas: Optional[List[ISA]] = None,
        os_list: Optional[List[OS]] = None,
        compilers: Optional[List[Compiler]] = None,
        pie_options: Optional[List[Pie]] = None,
        optimizations: Optional[List[Optimization]] = None,
        obfuscations: Optional[List[LLVMObfuscation]] = None,
        strip_options: Optional[List[Strip]] = None,
    ):
        self.isas = isas or list(ISA)
        self.os_list = os_list or list(OS)
        self.compilers = compilers or list(Compiler)
        self.pie_options = pie_options or list(Pie)
        self.optimizations = optimizations or (
            [] if obfuscations else list(Optimization)
        )
        self.obfuscations = obfuscations or (
            [] if optimizations else list(LLVMObfuscation)
        )
        self.strip_options = strip_options or list(Strip)


def collect_targets(
    subjects: List[str], spec: Optional[CollectionSpec] = None
) -> Tuple[List[Target], List[Target]]:
    targets: List[Target] = []
    skipped: List[Target] = []
    spec = spec or CollectionSpec()
    for args in itertools.product(
        subjects,
        spec.isas,
        spec.os_list,
        spec.compilers,
        spec.pie_options,
        itertools.chain(spec.optimizations, spec.obfuscations),
        spec.strip_options,
    ):
        t = Target(args[0], Traits(*args[1:-1]), args[-1])
        if (
            t.isa == ISA.x64 or (t.os == OS.ubuntu20 and t.compiler != Compiler.icx)
        ) and (
            t.flags not in LLVMObfuscation
            or (
                t.compiler == Compiler.clang
                and t.os == OS.ubuntu20
                and t.isa == ISA.x64
            )
        ):
            if _should_be_skipped(t):
                res = skipped
            else:
                res = targets
            res.append(t)

    return targets, skipped


def _should_be_skipped(t: Target):
    if t.os == OS.ubuntu16:
        if t.subject in [
            "asterisk",  # requires libjansson >= 2.11.
            "bitcoin",  # requires C++17 support
            "filezilla",  # requires C++17 support
            "gnome-calculator",  # new dependencies required (gee-0.8 found: NO found 0.18.0 but need: '>= 0.20.0')
            "libreoffice",  # gcc/clang too old
            "poppler",  # gcc/clang compile errors
            "samba",  # python version >= 3.6.0 required
            "sipwitch",  # gcc/clang compile errors
            "unrealircd",  # libargon2 required
            "vlc",  # gettext-0.19.8 or newer is required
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

    elif t.isa == ISA.arm:
        if t.subject in [
            "bind",
            "libreoffice",  # building fails: "workdir/UnpackedTarball/jfreereport_libloader/common_build.xml:1072: Compile failed"
        ]:  # "./gen -s . -t" fails
            return True
        if t.compiler == Compiler.clang:
            if t.subject == "monero":
                # tests/unit_tests/node_server.cpp:408:55: error: non-constant-expression cannot be narrowed from type 'unsigned long long' to 'size_t' (aka 'unsigned int') in initializer list [-Wc++11-narrowing]
                return True
    elif t.isa == ISA.arm64:
        if t.subject in [
            "snort3",  # "libdnet": cannot guess build type
            "filezilla",  # builds but cannot run: "Unable to initialize GTK+"
            "libreoffice",  # builds but cannot run: "terminate called after throwing an instance of 'com::sun::star::uno::DeploymentException'"
        ]:
            return True
        if t.subject == "libzmq" and (
            t.compiler != Compiler.gcc or t.flags != Optimization._1
        ):
            return True  # testsuite fails

    elif t.isa == ISA.x86:
        if t.subject in [
            "gnome-calculator",  # Lib-gee rquires a number of dependecies
            "monero",  # cmake issues
            "poppler",  # cmake issues
            "libreoffice",  # jawt library
            "sipwitch",
        ]:
            return True
        if t.compiler == Compiler.clang:
            if t.subject in [
                "redis",  # link errors: deps/hdr_histogram/hdr_histogram.c:73: undefined reference to `__atomic_fetch_add_8' and others
            ]:
                return True

        if t.subject == "vlc":
            # video_filter/deinterlace/yadif_template.h:134:9: error: 'asm' operand has impossible constraints
            if t.compiler == Compiler.clang and t.flags == Optimization._0:
                return True
            if t.compiler == Compiler.gcc and t.flags in [
                Optimization._0,
                Optimization.s,
            ]:
                return True
    if t.pie != Pie.pie:
        if t.subject in SO_SUBJECTS + [
            "gnome-calculator",
            "lighttpd",
            "memcached",
            "redis",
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
        if t.isa == ISA.x86:
            if t.subject in ["asterisk"]:
                # "libBlocksRuntime" is not available (no "libblocksruntime-dev:i386" package)
                return True
        if t.subject in [
            "bind",  # clang compiler error
            "gnome-calculator",  # gcc only supported
        ]:
            return True
        if t.subject == "hello":
            if t.flags in [Optimization._1, Optimization._2] or (
                t.flags == Optimization.s and t.pie == Pie.pie and t.os == OS.ubuntu16
            ):
                # the same as O3
                return True
            if t.flags == LLVMObfuscation.sub:
                # the same as LLVMObfuscation.fla
                return True
        if t.subject == "qmail" and t.flags == Optimization.fast:
            # the same as O3
            return True

        if t.subject == "vlc" and t.flags == Optimization._3:
            # the same as O2
            return True

        if t.flags in LLVMObfuscation:
            if t.subject in [
                "asterisk",  # "configure" error in "third-party/pjproject/source"
                "bitcoin",  # requires C++17 support
                "filezilla",  # requires C++17 support
                "libreoffice",  # must be at least Clang 5.0.2
                "memcached",  # "libclang_rt.profile-x86_64.a" missed + "-Wno-unused-command-line-argument" needed
                "monero",  # the -fla option: may only occur zero or one times
                "poppler",  # clang compile errors
                "snort3",  # "cannot find libdnet.so.1"
            ]:
                return True

            if t.subject == "samba" and t.pie == Pie.nopie:
                # unknown argument: '-no-pie'
                return True

            if t.flags == LLVMObfuscation.bcf and t.subject in [
                "anope",  # hangs on compiling "anope/include/version.cpp"
                "libzmq",  # hangs on compiling "src/address.cpp"
                "mosh",  # "configure" hangs on "checking whether std::shared_ptr is available..."
                "mysql",  # "configure" hangs on "Performing Test protobuf_HAVE_BUILTIN_ATOMICS"
                "sipwitch",  # hangs on compiling "service.cpp"
                "snort3",  # hangs on compiling "fst/daq_fst.cc"
                "squid",  # "configure" hangs on "checking whether linking without -latomic works..."
                "vlc",  # hangs
            ]:
                return True

    if t.compiler == Compiler.icx:
        if t.subject in [
            "mysql",  # error __FAST_MATH__ defined, refusing to compile
            "libreoffice",  # compilation error
            "gnome-calculator",  # gcc only supported
        ]:
            return True

        if t.subject == "hello" and t.flags in [Optimization._1, Optimization._2]:
            # the same as O3
            return True

        if t.subject == "vlc" and t.flags == Optimization._3:
            # the same as O2
            return True

        if t.flags not in [Optimization._0, Optimization._1]:
            if t.subject in ["bitcoin"]:
                # link errors
                return True

        if t.flags == Optimization.fast and t.subject in [
            "dnsmasq",
            "nginx",
            "qmail",
            "openssh",
            "pks",
            "sendmail",
            "zip",
        ]:
            # the same as O3
            return True

    is_haskell_subject = t.subject in [
        "ImplicitCAD",
        "kmonad",
        "pandoc",
        "shellcheck",
        "xmonad",
    ]
    if is_haskell_subject != (t.compiler == Compiler.ghc):
        return True
    if is_haskell_subject:
        if t.pie == Pie.pie:
            return True
        if t.flags in [Optimization._3, Optimization.s, Optimization.fast]:
            return True
        if t.os == OS.ubuntu16:
            return True
        if t.isa in [ISA.x86, ISA.arm64, ISA.arm]:
            return True

    is_ocaml_subject = t.subject in [
        "dune",
        "frama-c",
        "magic-trace",
        "mirage",
        "unison",
    ]
    if is_ocaml_subject != (t.compiler == Compiler.ocaml):
        return True
    if is_ocaml_subject:
        if t.pie == Pie.nopie:
            return True
        if t.flags not in [Optimization._1]:
            return True
        if t.os == OS.ubuntu16:
            return True
        if t.isa in [ISA.x86, ISA.arm64, ISA.arm]:
            return True

    is_go_subject = t.subject in [
        "crowdsec",
        "compose",
        "cli",
        "nsq",
        "osv-scanner",
    ]
    if is_go_subject != (t.compiler == Compiler.go):
        return True
    if is_go_subject:
        if t.flags not in [Optimization._0]:
            return True
        if t.os == OS.ubuntu16:
            return True
        if t.isa in [ISA.x86, ISA.arm64, ISA.arm]:
            return True

    is_gfortran_subject = t.subject in [
        "alscal",
        "dijkstra",
        "dijkstra_openmp",
        "f77_to_f90",
        "satisfy",
        "satisfy_openmp",
        "wordsnake",
    ]
    if is_gfortran_subject != (t.compiler == Compiler.gfortran):
        return True
    if is_gfortran_subject:
        if t.isa in [ISA.x86, ISA.arm64, ISA.arm]:
            return True
        if t.subject == "satisfy" and t.flags == Optimization._3 and t.os ==  OS.ubuntu16:
            return True # the same as O2

    if t.flags == Optimization.fast and t.subject in [
        "gnome-calculator",  # not supported
        "mysql",  # extra/duktape/duktape-2.6.0/src/duk_config.h:2893:2: error: #error __FAST_MATH__ defined, refusing to compile
    ]:
        return True

    return False


def binary_base(t: Target):
    compiler = "ollvm" if t.flags in LLVMObfuscation else t.compiler.value
    return (
        f"{t.isa.value}.{t.os.value}"
        f".{t.subject}.{compiler}.{t.flags.value}.{t.pie.value}"
        f".{t.strip.value}"
    )


def binary_name(t: Target):
    return binary_base(t) + BINARY_EXT


def is_binary_target(ext: str):
    return ext == BINARY_EXT


def parse_smoke_target(ext: str) -> Optional[str]:
    suffix = SMOKE_TEST_EXT
    return ext[: -len(suffix)] if ext.endswith(suffix) else None


def parse_eval_target(ext: str):
    suffix = FUNCTIONAL_TEST_EXT
    return ext[: -len(suffix)] if ext.endswith(suffix) else None


def group_targets_by_runner(
    targets: Sequence[Target],
    target_ext: List[str],
    use_sandbox_volume: bool = False,
    batch: bool = False,
    image: Optional[str] = None,
) -> Iterable[Tuple[Runner, List[MakeTargetT]]]:
    """Group targets by docker image and (maybe) sandbox volume so they
    could be made with one `make` call
    """
    if not batch:

        def make_runner(t: Target, ext: str) -> Runner:
            if use_sandbox_volume:
                volumes = {
                    sandbox_volume(t.isa, t.os): DOCKER_ROOT,
                    str(HOST_RESULTS): DOCKER_RESULTS,
                }
            else:
                volumes = {str(HOST_ROOT): DOCKER_ROOT}
            return Runner(image or _image(t, ext), volumes)

        return ((make_runner(t, e), [(t, e)]) for e in target_ext for t in targets)

    if image:
        targets_by_image = [(image, list(itertools.product(targets, target_ext)))]
    else:
        targets_by_image = list(_group_targets_by_image(targets, target_ext))
    if not use_sandbox_volume:
        return ((Runner(image), targets) for image, targets in targets_by_image)

    result: List[Tuple[Runner, List[MakeTargetT]]] = []
    for image, make_targets in targets_by_image:
        target_volumes = defaultdict(list)
        for t, ext in make_targets:
            target_volumes[sandbox_volume(t.isa, t.os)].append((t, ext))
        result.extend(
            (Runner(image, sandbox_volume_name), targets)
            for sandbox_volume_name, targets in target_volumes.items()
        )
    return result


def _group_targets_by_image(targets, exts) -> Iterable[Tuple[str, List[MakeTargetT]]]:
    group_by_image = defaultdict(list)
    for t in targets:
        for ext in exts:
            image = _image(t, ext)
            group_by_image[image].append((t, ext))

    return group_by_image.items()


def is_target_exclusive_for_subject_sandbox(ext: str):
    return any(
        f(ext) for f in [is_binary_target, parse_smoke_target, parse_eval_target]
    )


def _image(target: Target, ext: str):
    if ext in [".dyninst.rewritten", ".dyninst.afl"]:
        suffix = "dyninst"
    elif ext in [".e9patch.rewritten", ".e9patch.afl"]:
        suffix = "e9patch"
    elif ext in [".egalito.rewritten", ".egalito.afl"]:
        suffix = "egalito"
    elif ext in [".retrowrite.rewritten", ".retrowrite.afl"]:
        suffix = ""
    elif ext in [".mctoll.rewritten", ".mctoll.afl"]:
        suffix = ""
    elif ext in [".revng.rewritten"]:
        suffix = "revng"
    elif ext == ".zipr.rewritten":
        suffix = "zipr"
    elif ext == ".zipr.afl":
        suffix = "zafl"
    elif ext in [".ddisasm.S", ".ddisasm.att.S"]:
        suffix = ""
    else:
        if is_target_exclusive_for_subject_sandbox(ext):
            if props := try_load_properties(target.subject):
                return make_properties(target_traits(target), props).building_image.name
        return _generic_build_image(
            target.isa, target.os, target.compiler, target.flags, ext
        )

    result = DockerImage.ROOT_IMAGE
    if suffix:
        result += "/" + suffix
    return result


def _generic_build_image(
    isa: ISA,
    os: OS,
    compiler: Compiler,
    flags: Union[Optimization, LLVMObfuscation],
    ext: str,
):
    isa_tag = isa.value
    suffix = f"build:{isa_tag}.{os.value}"
    if compiler == Compiler.icx:
        suffix += ICX_IMAGE_SUFFIX
    elif is_binary_target(ext) and flags in LLVMObfuscation:
        suffix += ".ollvm"
    return DockerImage.ROOT_IMAGE + "/" + suffix
