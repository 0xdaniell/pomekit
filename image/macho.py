#!/usr/bin/python3 -I
"""Request iOS 26 launch behaviour for a copied pre-scene Expo Simulator app."""
import mmap
from pathlib import Path
import plistlib
import struct
import sys


def stamp(data):
    if len(data) < 32:
        raise ValueError("truncated Mach-O")
    magic, cpu, _, kind, count, size, _, _ = struct.unpack_from("<8I", data)
    if (magic, cpu, kind) != (0xFEEDFACF, 0x0100000C, 2):
        raise ValueError("expected a thin arm64 executable")
    at, end, sdk = 32, size + 32, None
    for _ in range(count):
        if at + 8 > end or end > len(data):
            raise ValueError("truncated load commands")
        cmd, length = struct.unpack_from("<II", data, at)
        if length < 8 or length % 8 or at + length > end:
            raise ValueError("invalid command size")
        if cmd == 0x32:  # LC_BUILD_VERSION
            if sdk is not None or length < 24 or struct.unpack_from("<I", data, at + 8)[0] != 7:
                raise ValueError("expected one iOS Simulator build version")
            sdk = at + 16
        at += length
    if at != end or sdk is None:
        raise ValueError("missing or inconsistent load commands")
    if struct.unpack_from("<I", data, sdk)[0] > 26 << 16:
        struct.pack_into("<I", data, sdk, 26 << 16)


def main(app):
    name = plistlib.loads((app / "Info.plist").read_bytes())["CFBundleExecutable"]
    if not isinstance(name, str) or name in ("", ".", "..") or name != Path(name).name or (app / name).is_symlink():
        raise ValueError("invalid simulator executable")
    with (app / name).open("r+b") as binary, mmap.mmap(binary.fileno(), 0) as data:
        stamp(data)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError, plistlib.InvalidFileException) as exc:
        sys.exit(f"pomekit: {exc}")
