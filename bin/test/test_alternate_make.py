import os
from pytest import fixture, mark

from alternate_make import (
    BINARY_EXT, Compiler, group_targets_by_env, ISA, Optimization, OS, Pie, Strip, Target)

def make_target(subject,
           isa=ISA.x64,
           os=OS.ubuntu20,
           compiler=Compiler.gcc,
           pie=Pie.pie,
           opt=Optimization._0,
           strip=Strip.nostrip
           ):
    return Target(isa, os, subject, compiler, pie, opt, strip)

class TestGroupTargetsByEnv:
    @fixture
    def target(self):
        return make_target("subject")

    @fixture
    def targets(self, target):
        return [target]

    @fixture
    def sandbox_volume(self):
        return False

    @fixture
    def results_volume(self):
        return None

    @fixture
    def batch(self):
        return False

    @fixture
    def targets_by_env(self, targets, sandbox_volume, results_volume, batch):
        return list(group_targets_by_env(
                    targets, [BINARY_EXT],
                    sandbox_volume=sandbox_volume,
                    results_volume=results_volume,
                    batch=batch))

    @fixture
    def env(self, targets_by_env):
        assert len(targets_by_env) == 1
        return targets_by_env[0][0]

    @fixture
    def strip_target(target):
        return make_target("subject", strip=Strip.strip)

    @fixture
    def nostrip_target(self):
        return make_target("subject", strip=Strip.nostrip)

    @mark.parametrize("targets", [[make_target("subject1"),
                                   make_target("subject2")]])
    def test_two_different_subject_targets(self, targets, targets_by_env):
        assert len(targets_by_env) == 2
        
        env1, env1_targets = targets_by_env[0]
        assert len(env1_targets) == 1
        assert env1_targets[0] == (targets[0], BINARY_EXT)
        
        env2, env2_targets = targets_by_env[1]
        assert len(env2_targets) == 1
        assert env2_targets[0] == (targets[1], BINARY_EXT)

        assert env2.make_cmd([]) == env1.make_cmd([])

    @mark.parametrize("targets,batch", [([make_target("subject1"),
                                          make_target("subject2")], True)])
    def test_two_different_subject_targets_batched(
            self, targets, targets_by_env):
        assert len(targets_by_env) == 1
        _, env_targets = targets_by_env[0]
        assert env_targets == [(t, BINARY_EXT) for t in targets]

    @mark.parametrize("sandbox_volume", [False, True])
    @mark.parametrize("results_volume", [None, "results_volume"])
    def test_env(self, env, sandbox_volume, results_volume):
        expected = ['docker', 'run', '--rm',
                    '-w', '/lifter-eval']
        if sandbox_volume:
            expected += ['-v', 'sandbox.x86_64.ubuntu20:/lifter-eval']
        else:
            expected += ['-v', f'{os.getcwd()}:/lifter-eval']
        if results_volume:
            expected += ['-v', 'results_volume:/lifter-eval/results']
        elif sandbox_volume:
            expected += ['-v', f'{os.getcwd()}/results:/lifter-eval/results']
        expected += ['registry.gitlab.com/grammatech/lifter-eval/build:x86_64.ubuntu20']
        assert env.make_cmd([]) == expected

    @mark.parametrize(
        "targets,batch", [([make_target("subject", isa=ISA.x64),
                            make_target("subject", isa=ISA.arm64)], True)])
    def test_targets_cannot_be_batched_if_require_different_docker_volumes(self, targets_by_env):
        assert len(targets_by_env) == 2

    @mark.parametrize("targets", [[make_target("subject", isa=ISA.x64),
                                   make_target("subject", isa=ISA.x86)]])
    @mark.parametrize("batch", [True])
    @mark.parametrize("sandbox_volume", [True])
    def test_targets_cannot_be_batched_if_require_different_sandbox(self, targets_by_env):
        assert len(targets_by_env) == 2
