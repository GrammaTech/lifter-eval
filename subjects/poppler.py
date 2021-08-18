#!/usr/bin/env python3
import driver

import os

class Handler(driver.Handler):
    this_dir = os.path.dirname(os.path.abspath(__file__))
    poppler_dir = os.path.join(this_dir, "poppler")
    build_dir = os.path.join(poppler_dir, "build")
    binary_name = "libpoppler.so.112.0.0"
    binary_path = os.path.join(build_dir, binary_name)
    image = "registry.gitlab.com/metis/lifter-eval/poppler"
    container_build_dir = "/poppler/build"

    def compile(self):
        driver.run_cmd(
            ["docker", "build",
             "-f", os.path.join(self.this_dir, "poppler.dockerfile"),
             "-t", self.image,
             self.poppler_dir])
        
        os.makedirs(self.build_dir, exist_ok=True)
        compiler = os.environ["CC"]
        cflags = os.environ["CFLAGS"]
        cpp_compiler = {"gcc": "g++", "clang": "clang++"}
        env = {"CC": compiler, "CXX": cpp_compiler[compiler],
               "CFLAGS": cflags, "CXXFLAGS": cflags,
               "LDFLAGS": os.environ["LDFLAGS"]}
        cmd = ["cmake -DCMAKE_VERBOSE_MAKEFILE:BOOL=ON ..", "make"]
        with driver.ContainerScope(self.image,
                                   driver.as_bash_args(cmd),
                                   cwd=self.container_build_dir,
                                   env=env) as c:
            c.start()
            c.commit(self.image)
            c.copy_to_host(f"{self.container_build_dir}/{self.binary_name}",
                           self.binary_path)

    def binaries(self):
        return [self.binary_path]

    def evaluate(self):
        with driver.ContainerScope(self.image,
                                   ["make", "test"],
                                   cwd=self.container_build_dir) as c:
            c.copy_from_host(self.binary_path, self.container_build_dir)
            c.start()

driver.main(Handler())