"""Compile the dependency-free Rust library into the platform wheel."""

import os
import subprocess
from pathlib import Path
from platform import machine

from setuptools import Extension, setup
from setuptools.command.bdist_wheel import bdist_wheel
from setuptools.command.build_ext import build_ext


class PlatformWheel(bdist_wheel):
    def get_tag(self):
        # ctypes uses the Rust C ABI. No CPython extension API is involved.
        _, _, platform = super().get_tag()
        # A universal Python can host either architecture, but rustc
        # emits only the host slice. Keep setuptools' macOS minimum.
        if platform.endswith("_universal2"):
            platform = platform.removesuffix("universal2") + machine()
        return "py3", "none", platform


class RustBuild(build_ext):
    def get_ext_filename(self, fullname):
        # Use a suffix that every supported Python version can discover.
        name = os.path.join(*fullname.split("."))
        return name + (".pyd" if os.name == "nt" else ".so")

    def build_extension(self, ext):
        target = Path(self.get_ext_fullpath(ext.name))
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "--crate-name=tablesuppress",
                "--crate-type=cdylib",
                "-O",
                "-C",
                "strip=symbols",
                "engine/lib.rs",
                "-o",
                str(target),
            ],
            check=True,
        )


setup(
    ext_modules=[Extension("tablesuppress._engine", sources=[])],
    cmdclass={"build_ext": RustBuild, "bdist_wheel": PlatformWheel},
)
