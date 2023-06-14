from lifter_eval.tool import transform_registry


def test_transform_registry():
    assert sorted([t.ext for t in transform_registry]) == [
        ".afl.errno",
        ".ddisasm.rewritten",
        ".dyninst.afl.errno",
        ".zipr.afl.errno",
    ]
