#!/usr/bin/env python3
import driver

import os

class Handler(driver.Handler):
    this_dir = os.path.dirname(os.path.abspath(__file__))
    poppler_dir = os.path.join(this_dir, "poppler")
    poppler_test_dir = os.path.join(this_dir, "poppler_test")
    build_dir = os.path.join(poppler_dir, "build")
    binary_name = "libpoppler.so.112.0.0"
    binary_path = os.path.join(build_dir, binary_name)

    def compile(self):
        os.makedirs(self.build_dir, exist_ok=True)
        compiler = os.environ["CC"]
        cflags = os.environ["CFLAGS"]
        cpp_compiler = {"gcc": "g++", "clang": "clang++", "icx": "icpx"}
        env = os.environ.copy()
        env.update({"CC": compiler, "CXX": cpp_compiler[compiler],
               "CFLAGS": cflags, "CXXFLAGS": cflags,
               "LDFLAGS": os.environ["LDFLAGS"]})
        cmd = ["rm -f CMakeCache.txt",
               f"cmake -DTESTDATADIR={self.poppler_test_dir}"
                     " -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON ..",
              "make"]
        driver.run_cmd(driver.as_bash_args(cmd), cwd=self.build_dir, env=env)

    def binaries(self):
        return [self.binary_path]

    def evaluate(self):
        driver.run_cmd(["make", "test"], cwd=self.build_dir)

driver.main(Handler())
