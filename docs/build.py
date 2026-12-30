"""Build the public site from the same files that readers see on GitHub."""

import re
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from mkdocs.commands.build import build
from mkdocs.config import load_config

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
REPO = "https://github.com/ThomasHepworth/table_suppression/blob/main/"


def main():
    sources = {p.resolve(): p.name for p in DOCS.glob("*.md")}
    sources[ROOT / "README.md"] = "index.md"
    for name in ("CONTRIBUTING.md", "SECURITY.md"):
        sources[ROOT / ".github" / name] = name

    def link(match):
        target, anchor = match.groups()
        if "://" in target:
            return match[0]
        path = (source.parent / target).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Broken link in {source.name} to {target}")
        dest = sources.get(path, REPO + path.relative_to(ROOT).as_posix())
        return f"]({dest}{anchor})"

    with TemporaryDirectory() as tmp:
        for source, name in sources.items():
            body = source.read_text(encoding="utf-8").replace(
                "https://raw.githubusercontent.com/ThomasHepworth/table_suppression/main/",
                "",
            )
            body = re.sub(r"\]\(([^)#]+)([^)]*)\)", link, body)
            body = body.replace(REPO + "docs/assets/", "assets/")
            (Path(tmp) / name).write_text(body, encoding="utf-8")
        copytree(DOCS / "assets", Path(tmp) / "assets")
        build(
            load_config(
                config_file=str(DOCS / "mkdocs.yml"),
                docs_dir=tmp,
                site_dir=str(DOCS / "site"),
                strict=True,
            )
        )


if __name__ == "__main__":
    main()
