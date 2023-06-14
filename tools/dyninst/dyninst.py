from lifter_eval.tool import AFLSmokeTransform, Transform, register


@register
class DyninstTransform(Transform):
    ext = ".dyninst" + AFLSmokeTransform.ext
    afl_env = {"AFL_SKIP_BIN_CHECK": "1"}
