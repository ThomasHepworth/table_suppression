"""Compile the dependency-free Rust library into the platform wheel."""
import subprocess
from pathlib import Path

from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext


class RustBuild(build_ext):
    def build_extension(self, ext):
        target = Path(self.get_ext_fullpath(ext.name))
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            "rustc", "--edition=2021", "--crate-name=tablesuppress",
            "--crate-type=cdylib", "-O", "-C", "strip=symbols",
            "engine/lib.rs", "-o", str(target),
        ], check=True)


setup(
    ext_modules=[Extension("tablesuppress._engine", sources=[])],
    cmdclass={"build_ext": RustBuild},
)
