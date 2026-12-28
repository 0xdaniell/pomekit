#!/usr/bin/env python3
"""Interleave separate and combined reads of an idle phone at full resolution."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import time

CLI = Path(__file__).resolve().parents[1] / "pomekit"


def trial(folder, combined):
    out = folder / "screen.png"
    out.unlink(missing_ok=True)
    start = time.monotonic_ns()
    tree = subprocess.check_output([CLI, "see", "--json", *(["--shot", out] if combined else [])], cwd=folder, timeout=45)
    if not combined:
        subprocess.run([CLI, "shot", out], cwd=folder, check=True, stdout=subprocess.DEVNULL, timeout=45)
    elapsed = (time.monotonic_ns() - start) / 1_000_000
    with out.open("rb") as f:
        header = f.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack_from(">II", header, 16) != (1206, 2622):
        raise ValueError("expected a 3× portrait PNG")
    if not json.loads(tree) or b"Settings" not in tree:
        raise ValueError("expected a populated home screen with Settings")
    return round(elapsed, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=int, default=12)
    args = parser.parse_args()
    if args.pairs < 2 or args.pairs % 2:
        parser.error("use a positive even number of pairs")
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        try:
            subprocess.run([CLI, "up"], cwd=d, check=True, stdout=subprocess.DEVNULL, timeout=330)
            subprocess.run([CLI, "shot", d / "screen.png", "--populated=60"], cwd=d, check=True,
                           stdout=subprocess.DEVNULL, timeout=75)
            for mode in (False, True):
                trial(d, mode)
            result = {"load": os.getloadavg(), "resolution": [1206, 2622], "pairs_ms": []}
            for index in range(args.pairs):
                order = (True, False) if index % 2 else (False, True)
                result["pairs_ms"].append({("combined" if mode else "separate"): trial(d, mode) for mode in order})
            print(json.dumps(result, indent=2))
        finally:
            subprocess.run([CLI, "down"], cwd=d, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
