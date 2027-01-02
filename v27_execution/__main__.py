"""Offline versioned evidence bundles. Existing output paths are never reused."""

import argparse
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from .engine import SCENARIOS, require
from .replay import DEFAULT, PIN, run, sha


def verify(path: Path):
    manifest = json.loads((path / "manifest.json").read_text())
    require(
        manifest["version"] == 27
        and manifest["sources"] == PIN
        and manifest["reconciled"] == 1232,
        "source manifest",
    )
    require(
        set(manifest["outputs"]) == {"events.csv", "results.json", "pretrade.json"},
        "missing artifacts",
    )
    for name, value in manifest["outputs"].items():
        p = path / name
        require(
            p.is_file() and not p.is_symlink() and sha(p) == value,
            "integrity failure " + name,
        )
    require(
        manifest["scenarios"] == [asdict(s) for s in SCENARIOS]
        and manifest["fees"]
        == json.loads(json.dumps([asdict(f) for f in DEFAULT], default=str)),
        "configuration drift",
    )
    return manifest["reconciled"]


def publish(root: Path, dest: Path):
    lock = dest.with_name(dest.name + ".lock")
    lock.mkdir()
    try:
        require(not dest.exists() and not dest.is_symlink(), "output already exists")
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            stage = Path(tmp) / "evidence"
            stage.mkdir()
            n = run(root, stage)
            m = {
                "version": 27,
                "reconciled": n,
                "sources": PIN,
                "scenarios": [asdict(s) for s in SCENARIOS],
                "fees": [asdict(f) for f in DEFAULT],
                "outputs": {p.name: sha(p) for p in stage.iterdir()},
            }
            (stage / "manifest.json").write_text(
                json.dumps(m, sort_keys=True, indent=2, default=str)
            )
            verify(stage)
            stage.rename(dest)
            return n
    finally:
        lock.rmdir()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["run", "verify"])
    p.add_argument("output", type=Path)
    p.add_argument("--root", type=Path, default=Path("."))
    a = p.parse_args()
    try:
        n = publish(a.root, a.output) if a.action == "run" else verify(a.output)
        print(json.dumps({"ok": True, "reconciled": n}))
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as exc:
        print(
            json.dumps({"ok": False, "error": type(exc).__name__, "reason": str(exc)}),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
