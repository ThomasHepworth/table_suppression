"""Compile the dependency-free Rust library into the platform wheel."""

import os
import shutil
import subprocess
from pathlib import Path
from platform import machine

from setuptools import Extension, setup
from setuptools.command.bdist_wheel import bdist_wheel
from setuptools.command.build_ext import build_ext
from setuptools.command.sdist import sdist

# A checkout shares Rust with R. A source archive contains its own copy.
HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "rust/lib.rs").is_file() else HERE.parent


class SourceArchive(sdist):
    def make_release_tree(self, base_dir, files):
        super().make_release_tree(base_dir, files)
        destination = Path(base_dir)
        (destination / "rust").mkdir(exist_ok=True)
        for source in (ROOT / "rust").glob("*.rs"):
            shutil.copyfile(source, destination / "rust" / source.name)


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
                "--crate-name=table_suppress",
                "--crate-type=cdylib",
                "-O",
                "-C",
                "strip=symbols",
                str(ROOT / "rust/lib.rs"),
                "-o",
                str(target),
            ],
            check=True,
        )


setup(
    ext_modules=[Extension("table_suppress._engine", sources=[])],
    cmdclass={"sdist": SourceArchive, "build_ext": RustBuild, "bdist_wheel": PlatformWheel},
)
