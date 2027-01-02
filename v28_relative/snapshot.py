"""Read a single timestamped valuation request. No order generation."""

import json
import sys
from datetime import datetime
from pathlib import Path

from v27_execution.engine import require

from .value import Quote, basket, carry, parity


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "duplicate input key")
    return d


def quote(raw):
    q = dict(raw)
    for k in ("observed", "known", "expiry"):
        if k in q:
            q[k] = datetime.fromisoformat(q[k])
    return Quote(**q)


def evaluate(request):
    data = dict(request)
    kind = data.pop("type")
    require(data.pop("currency") == "INR", "currency")
    data["now"] = datetime.fromisoformat(data["now"])
    if kind == "basket":
        data["known"] = datetime.fromisoformat(data["known"])
        data["etf"] = quote(data["etf"])
        data["quotes"] = {k: quote(v) for k, v in data["quotes"].items()}
        return basket(**data)
    require(kind in ("carry", "parity"), "unknown type")
    for field in ["spot", "future"] if kind == "carry" else ["call", "put", "future"]:
        data[field] = quote(data[field])
    return (carry if kind == "carry" else parity)(**data)


if __name__ == "__main__":
    try:
        request = json.loads(Path(sys.argv[1]).read_text(), object_pairs_hook=unique)
        print(
            json.dumps(
                {
                    "ok": True,
                    "valuation": evaluate(request),
                    "execution_qualified": False,
                },
                allow_nan=False,
            )
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ArithmeticError,
        IndexError,
        AttributeError,
    ) as e:
        print(json.dumps({"ok": False, "reason": str(e)}), file=sys.stderr)
        sys.exit(1)
