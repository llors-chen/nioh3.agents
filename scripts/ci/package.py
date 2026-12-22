"""Build a reproducible file selection without runtime data or local paths."""

from zipfile import ZIP_DEFLATED, ZipFile

from nioh.knowledge.store import ROOT, checked


def build():
    dest = checked("dist/nioh3-agents.zip")
    dest.parent.mkdir(exist_ok=True)
    files = [
        "AGENTS.md",
        "README.md",
        "PLAN.md",
        "CHANGELOG.md",
        "pyproject.toml",
        "uv.lock",
        ".gitignore",
        "config/models/model.example.toml",
    ]
    for folder, allowed in [
        ("nioh", {".py", ".html", ".css", ".js", ".svg"}),
        ("scripts", {".ps1", ".py"}),
        ("tests", {".py"}),
        ("docs", {".md"}),
        (".github/workflows", {".yml"}),
    ]:
        files.extend(
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / folder).rglob("*")
            if p.suffix in allowed
        )
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as z:
        for name in sorted(files):
            z.write(checked(name), name)
    print(dest.name, len(files))


if __name__ == "__main__":
    build()
