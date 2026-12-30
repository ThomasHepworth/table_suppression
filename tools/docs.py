"""Build a static site from the package's canonical Markdown guides."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from mkdocs.commands.build import build
from mkdocs.config import load_config

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/ThomasHepworth/table_suppression/blob/main/"
ASSET = "https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/"


def main():
    with TemporaryDirectory() as tmp:
        docs = Path(tmp)
        sources = {p.name: p for p in ROOT.glob("*.md")}
        sources.update({p.name: p for p in (ROOT / "docs").glob("*.md")})
        sources["workforce.md"] = ROOT / "benchmarks/README.md"
        sources["index.md"] = sources.pop("README.md")
        for name, source in sources.items():
            body = source.read_text(encoding="utf-8")
            for prefix in (REPO, ASSET, "../"):
                body = body.replace("](" + prefix, "](")
            for path, dest in (("README.md", "index.md"), ("benchmarks/README.md", "workforce.md"),
                               ("docs/releases.md", "releases.md"), ("docs/linked.md", "linked.md"), ("tests/", REPO + "tests/"),
                               (".github/", REPO + ".github/")):
                body = body.replace("](" + path, "](" + dest)
            (docs / name).write_text(body, encoding="utf-8")
        (docs / "examples").mkdir()
        for ext in ("html", "gif"):
            name = "examples/suppression." + ext
            copyfile(ROOT / name, docs / name)
        build(load_config(config_file=str(ROOT / "mkdocs.yml"), docs_dir=tmp, strict=True))


if __name__ == "__main__":
    main()
