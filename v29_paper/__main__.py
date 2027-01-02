import argparse
from pathlib import Path

from .forward import freeze, resolve
from .replay import run


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="action", required=True)
    for k in ["run", "freeze", "resolve"]:
        q = sub.add_parser(k)
        if k == "resolve":
            q.add_argument("record", type=Path)
            q.add_argument("report", type=Path)
        else:
            q.add_argument("--root", default=Path("."), type=Path)
        q.add_argument("output", type=Path)
    a = p.parse_args()
    if a.action == "resolve":
        resolve(a.record, a.report, a.output)
    else:
        (run if a.action == "run" else freeze)(a.root, a.output)


if __name__ == "__main__":
    main()
