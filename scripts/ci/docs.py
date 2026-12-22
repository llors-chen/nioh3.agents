"""Check documentation for tracked and new project files, plus CI change coverage."""

import os
import re
import subprocess
from pathlib import Path


def git(*args):
    output = subprocess.check_output(["git", *args])
    return set(output.decode("utf8").strip("\0").split("\0")) - {""}


def check():
    files = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    base = os.getenv("DOCS_BASE", "")
    changes = git("diff", "--name-only", "-z", base, "HEAD") if base and base.strip("0") else files
    errors = []
    for name in sorted(files):
        path = Path(name)
        if (
            name.startswith("config/")
            and name != "config/models/model.example.toml"
            or path.suffix.lower() in {".key", ".pem", ".secret"}
            or path.name.startswith(".env")
            or re.search(rb"(?i)\bsk-[a-z0-9_-]{16,}", path.read_bytes())
        ):
            errors.append("检测到疑似凭据或私有配置，停止交付")
        if name.startswith("docs/") or name in {"README.md", "PLAN.md", "CHANGELOG.md"}:
            continue
        if name not in {
            "pyproject.toml",
            "uv.lock",
            "AGENTS.md",
            ".gitignore",
            "nioh/__init__.py",
            "config/models/model.example.toml",
        } and (len(path.parts) < 3 or path.parts[0] not in {"nioh", "scripts", "tests", ".github"}):
            errors.append("检查目录层级或敏感文件 " + name)
        latest = f"docs/latest/{name}.md"
        history = f"docs/changes/{name}.md"
        for target, fields in [
            (latest, ["职责", "调用", "输入", "输出", "权限", "验证"]),
            (history, ["版本", "验证"]),
            ("CHANGELOG.md", ["版本", "验证"]),
        ]:
            if target not in files or not all(
                k in Path(target).read_text(encoding="utf8") for k in fields
            ):
                errors.append("缺少文档或字段 " + target)
            elif name in changes and target not in changes:
                errors.append("改动未同步 " + target)
    if errors:
        raise SystemExit("\n".join(sorted(set(errors))))
    print("分级目录、文件说明与变更日志检查通过")


if __name__ == "__main__":
    check()
