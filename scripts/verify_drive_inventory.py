"""Check the original Drive project snapshot without writes or network access."""
import argparse
import hashlib
import json
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Local copy of the KarnQuantAI Drive folder")
    args = parser.parse_args()
    catalog = Path(__file__).resolve().parents[1] / "data" / "drive_inventory.json"
    entries = json.loads(catalog.read_text(encoding="utf-8"))
    missing = invalid = valid = 0
    for entry in entries:
        path = args.root / entry["path"]
        if not path.is_file():
            print("MISSING", entry["path"])
            missing += 1
            continue
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if path.stat().st_size != entry["size_bytes"] or digest != entry["sha256"]:
            print("MISMATCH", entry["path"])
            invalid += 1
        else:
            valid += 1
    print(f"Verified {valid}/{len(entries)}; missing={missing}; mismatches={invalid}")
    return int(bool(missing or invalid))

if __name__ == "__main__":
    raise SystemExit(main())
