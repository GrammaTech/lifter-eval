from lifter_eval.tool import AFLSmokeTransform, Transform, register


@register
class ZiprTransform(Transform):
    ext = ".zipr" + AFLSmokeTransform.ext
    env_vars = {"AFL_SKIP_BIN_CHECK": "1"}
