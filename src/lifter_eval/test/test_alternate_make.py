from pytest import fixture, mark

from lifter_eval.target import (
    BINARY_EXT, REPO_ROOT, Traits, group_targets_by_env, ISA, Strip, Target)

class TestGroupTargetsByEnv:
    @fixture
    def target(self):
        return Target("subject")

    @fixture
    def targets(self, target):
        return [target]

    @fixture
    def sandbox_volume(self):
        return False

    @fixture
    def batch(self):
        return False

    @fixture
    def targets_by_env(self, targets, sandbox_volume, batch):
        return list(group_targets_by_env(
                    targets, [BINARY_EXT],
                    use_sandbox_volume=sandbox_volume,
                    batch=batch))

    @fixture
    def env(self, targets_by_env):
        assert len(targets_by_env) == 1
        return targets_by_env[0][0]

    @fixture
    def strip_target(target):
        return Target("subject", strip=Strip.strip)

    @fixture
    def nostrip_target(self):
        return Target("subject", strip=Strip.nostrip)

    @mark.parametrize("targets", [[Target("subject1"),
                                   Target("subject2")]])
    def test_two_different_subject_targets(self, targets, targets_by_env):
        assert len(targets_by_env) == 2

        env1, env1_targets = targets_by_env[0]
        assert len(env1_targets) == 1
        assert env1_targets[0] == (targets[0], BINARY_EXT)

        env2, env2_targets = targets_by_env[1]
        assert len(env2_targets) == 1
        assert env2_targets[0] == (targets[1], BINARY_EXT)

        assert env2.make_cmd([]) == env1.make_cmd([])

    @mark.parametrize("targets,batch", [([Target("subject1"),
                                          Target("subject2")], True)])
    def test_two_different_subject_targets_batched(
            self, targets, targets_by_env):
        assert len(targets_by_env) == 1
        _, env_targets = targets_by_env[0]
        assert env_targets == [(t, BINARY_EXT) for t in targets]

    @mark.parametrize("sandbox_volume", [False, True])
    def test_env(self, env, sandbox_volume):
        expected = ['docker', 'run', '--rm',
                    '-i', '-w', '/lifter-eval']
        if sandbox_volume:
            expected += ['-v', 'sandbox.x86_64.ubuntu20:/lifter-eval']
            expected += ['-v', f'{REPO_ROOT / "results"}:/lifter-eval/results']
        else:
            expected += ['-v', f'{REPO_ROOT}:/lifter-eval']
        expected += ['registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20']
        assert env.make_cmd([]) == expected

    @mark.parametrize(
        "targets,batch", [([Target("subject", Traits(isa=ISA.x64)),
                            Target("subject", Traits(isa=ISA.arm64))], True)])
    def test_targets_cannot_be_batched_if_require_different_docker_volumes(self, targets_by_env):
        assert len(targets_by_env) == 2

    @mark.parametrize("targets", [[Target("subject", Traits(isa=ISA.x64)),
                                   Target("subject", Traits(isa=ISA.x86))]])
    @mark.parametrize("batch", [True])
    @mark.parametrize("sandbox_volume", [True])
    def test_targets_cannot_be_batched_if_require_different_sandbox(self, targets_by_env):
        assert len(targets_by_env) == 2
