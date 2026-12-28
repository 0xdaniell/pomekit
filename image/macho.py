#!/usr/bin/python3 -I
"""Inspect a thin Mach-O. In the build image, adjust only the copied Expo simulator executable."""
import json
from pathlib import Path
import plistlib
import struct
import sys
import zipfile

PLATFORMS = {1: "macos", 2: "ios", 3: "tvos", 4: "watchos", 6: "maccatalyst", 7: "ios-simulator",
             8: "tvos-simulator", 9: "watchos-simulator", 11: "visionos", 12: "visionos-simulator"}


def commands(data):
    if len(data) < 32:
        raise ValueError("truncated Mach-O")
    magic, cpu, _, kind, count, length, _, _ = struct.unpack_from("<8I", data)
    if magic != 0xFEEDFACF or cpu != 0x0100000C or kind != 2:
        raise ValueError("expected a thin arm64 Mach-O executable")
    at, end = 32, length + 32
    if end > len(data):
        raise ValueError("truncated load commands")
    for _ in range(count):
        if at + 8 > end:
            raise ValueError("truncated command")
        cmd, size = struct.unpack_from("<II", data, at)
        if size < {0x32: 24, 0x1D: 16}.get(cmd, 8) or size % 8 or at + size > end:
            raise ValueError("invalid command size")
        yield cmd, at
        at += size
    if at != end:
        raise ValueError("inconsistent load command count")


def version(value):
    major, minor, patch = value >> 16, value >> 8 & 255, value & 255
    return f"{major}.{minor}" + (f".{patch}" if patch else "")


def describe(data):
    result = {"arch": "arm64", "code_signature_command": False}
    for cmd, at in commands(data):
        if cmd == 0x32:
            platform, minimum, sdk = struct.unpack_from("<III", data, at + 8)
            result.update(platform=PLATFORMS.get(platform, f"unknown-{platform}"), minimum=version(minimum), sdk=version(sdk))
        if cmd == 0x1D:
            result["code_signature_command"] = True
    if "platform" not in result:
        raise ValueError("no LC_BUILD_VERSION")
    return result


def stamp(data, target):
    # Pre-scene Expo apps depend on iOS 26 launch behavior. Do not modify device artifacts.
    if describe(data)["platform"] != "ios-simulator":
        raise ValueError("only iOS Simulator executables may be stamped")
    major, minor = (int(p) for p in f"{target}.0".split(".")[:2])
    for cmd, at in commands(data):
        if cmd == 0x32:
            struct.pack_into("<I", data, at + 16, major << 16 | minor << 8)


def executable(info):
    if not isinstance(info, dict):
        raise ValueError("invalid bundle manifest")
    name = info.get("CFBundleExecutable")
    if not isinstance(name, str) or name in ("", ".", "..") or name != Path(name).name:
        raise ValueError("invalid CFBundleExecutable")
    return name


def header(stream):
    # Inspection needs only load commands, even for a large compressed executable.
    data = stream.read(32)
    if len(data) == 32:
        data += stream.read(min(struct.unpack_from("<I", data, 20)[0], 16 << 20))
    return describe(data)


def inspect_ipa(path):
    """Read the top-level app without unpacking it or inspecting extension binaries."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        manifests = [p for p in names if p.startswith("Payload/") and p.endswith(".app/Info.plist") and p.count("/") == 2]
        if len(manifests) != 1:
            raise ValueError("expected one top-level Payload/*.app/Info.plist")
        manifest = manifests[0]
        if z.getinfo(manifest).file_size > 4 << 20:
            raise ValueError("oversized app manifest")
        info = plistlib.loads(z.read(manifest))
        prefix = manifest.removesuffix("Info.plist")
        program = prefix + executable(info)
        if names.count(program) != 1:
            raise ValueError("missing or duplicate main executable in archive")
        with z.open(program) as f:
            return {"bundle": info.get("CFBundleIdentifier"), "profile_present": prefix + "embedded.mobileprovision" in names,
                    **header(f)}


def main(path, target=None):
    metadata = {}
    program = path
    if path.is_dir():
        folder = path / "Contents" if (path / "Contents/Info.plist").is_file() else path
        info = plistlib.loads((folder / "Info.plist").read_bytes())
        name = executable(info)
        program = (folder / "MacOS" if folder != path else folder) / name
        if not program.resolve().is_relative_to(path.resolve()):
            raise ValueError("executable outside bundle")
        metadata = {"bundle": info.get("CFBundleIdentifier"), "profile_present": (folder / "embedded.mobileprovision").is_file()
                    or (folder / "embedded.provisionprofile").is_file()}
    elif path.suffix.lower() == ".ipa" and not target:
        print(json.dumps(inspect_ipa(path)))
        return
    if target:
        data = bytearray(program.read_bytes())
        stamp(data, target)
        program.write_bytes(data)
    else:
        with program.open("rb") as f:
            print(json.dumps({**metadata, **header(f)}))



if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), *sys.argv[2:])
    except (OSError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, plistlib.InvalidFileException) as exc:
        sys.exit(f"pomekit: {exc}")
