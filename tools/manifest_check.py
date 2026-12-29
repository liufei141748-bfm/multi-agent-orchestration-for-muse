#!/usr/bin/env python3
"""Manifest checker: layer 1 of verification — identity.

Given a delivery directory and a manifest JSON of the form
  {"artifacts": [{"file": "report.md", "sha256": "<hex>"}, ...]}
verifies that every artifact exists and its sha256 matches.
Self-reported completion is not evidence; fingerprints are.

Usage:
  python3 manifest_check.py <delivery_dir> <manifest.json>
  python3 manifest_check.py --make <delivery_dir> file1 file2 ...   # print a manifest skeleton
Exit codes: 0 = all present and matching, 2 = mismatch/missing, 1 = usage/IO error.
"""
import hashlib
import json
import os
import sys


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    args = sys.argv[1:]
    if args and args[0] == "--make":
        if len(args) < 3:
            print(__doc__); return 1
        base, files = args[1], args[2:]
        out = {"artifacts": [{"file": fn, "sha256": sha256_of(os.path.join(base, fn))}
                             for fn in files]}
        print(json.dumps(out, indent=2))
        return 0
    if len(args) != 2:
        print(__doc__); return 1
    base, manifest_path = args
    try:
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"manifest_check: cannot read manifest: {e}")
        return 1
    if not isinstance(manifest, dict) or not isinstance(manifest.get("artifacts"), list):
        print("manifest_check: INVALID manifest — expected an object with an 'artifacts' list. Delivery is blocked.")
        return 2
    bad = 0
    for item in manifest["artifacts"]:
        if not isinstance(item, dict) or "file" not in item or "sha256" not in item:
            print(f"  MALFORMED entry: {item!r}")
            bad += 1
            continue
        path = os.path.join(base, item["file"])
        if not os.path.exists(path):
            print(f"  MISSING  {item['file']}")
            bad += 1
        elif sha256_of(path) != item["sha256"]:
            print(f"  MISMATCH {item['file']} (fingerprint differs — wrong or altered file)")
            bad += 1
        else:
            print(f"  OK       {item['file']}")
    if bad:
        print(f"manifest_check: FAILED — {bad} problem(s). Delivery is blocked.")
        return 2
    print("manifest_check: OK — all artifacts present, fingerprints match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
