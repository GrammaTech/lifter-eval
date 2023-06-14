from pathlib import Path
from shlex import quote
from typing import Dict, List, Optional, Type
from lifter_eval.subject_properties import SubjectProperties


SMOKE_TEST_EXT = ".errno"


class Transform:
    ext = ""  # to be overridden
    env_vars: Dict[str, str] = {}
    timeout = "4h"

    def __init__(self, subject: SubjectProperties, binary_rel_path: Path):
        self.__subject = subject
        self.__binary_rel_path = binary_rel_path

    @property
    def subject(self):
        return self.__subject

    @property
    def cmd(self) -> List[str]:
        raise Exception("`Transform.cmd` must be overridden")

    @property
    def input_path(self) -> Path:
        raise self.subject.env.results_path(self.__binary_rel_path)


class Registry:
    def __init__(self):
        self.__transforms: List[Type[Transform]] = []

    def __iter__(self):
        return iter(self.__transforms)

    def register(self, transform: Type[Transform]):
        self.__transforms.append(transform)

    def find(self, binary_rel_path: Path) -> Optional[Type[Transform]]:
        match = [t for t in self.__transforms if binary_rel_path.name.endswith(t.ext)]
        if len(match) == 0:
            return None
        return max(match, key=lambda t: len(t.ext))


transform_registry = Registry()


def register(transform: Type[Transform]):
    """Decorator to register `Transform`"""
    transform_registry.register(transform)
    return transform


@register
class AFLSmokeTransform(Transform):
    ext = ".afl" + SMOKE_TEST_EXT
    timeout = "2m"

    @property
    def cmd(self) -> List[str]:
        props = self.subject
        script = props.env.root() / "tools" / "afl-fuzz-smoke.sh"
        result = [
            "timeout",
            self.timeout,
            script.as_posix(),
            props.binary_path.as_posix(),
        ]
        if extra_args := props.afl_args:
            result.extend(map(quote, extra_args))
        return result
