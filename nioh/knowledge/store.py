"""Keep snapshots in the project, with a single atomic replacement."""

import json
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).absolute().parents[2]
SNAPSHOT = "data/knowledge.json"


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def checked(name):
    p = Path(name)
    if p.anchor or ".." in p.parts or not p.parts or ":" in str(p):
        raise ValueError("路径越界")
    current = ROOT
    for part in ("", *p.parts):
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if is_link(info) or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1):
            raise ValueError("禁止链接路径")
    if not current.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("路径越界")
    return current


def save(data):
    dest = checked(SNAPSHOT)
    dest.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
        os.replace(tmp, checked(SNAPSHOT))
    finally:
        tmp.unlink(missing_ok=True)


def load():
    return json.loads(checked(SNAPSHOT).read_text(encoding="utf8"))
