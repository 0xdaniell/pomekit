#!/usr/bin/env python3
"""Exercise the compiler, linker and debugger from an empty project. Does not boot a phone."""
import json
from pathlib import Path
import plistlib
import struct
import zipfile
import subprocess
import tempfile
import time

CLI = Path(__file__).resolve().parents[1] / "pomekit"
# Independent of the driver table, from mach-o/loader.h in the SDK.
TARGETS = {"ios": 2, "ios-simulator": 7, "macos": 1, "watchos": 4, "watchos-simulator": 9,
           "tvos": 3, "tvos-simulator": 8, "visionos": 11, "visionos-simulator": 12}


def platform(path):
    data = path.read_bytes()
    magic, cpu, _, kind, count, *_ = struct.unpack_from("<8I", data)
    if (magic, cpu, kind) != (0xFEEDFACF, 0x0100000C, 2):
        raise ValueError("expected a thin arm64 Mach-O executable")
    at = 32
    for _ in range(count):
        cmd, size = struct.unpack_from("<II", data, at)
        if cmd == 0x32:
            return struct.unpack_from("<III", data, at + 8)
        at += size
    raise ValueError("missing LC_BUILD_VERSION")


def check(d, *args, expected=""):
    start = time.monotonic()
    r = subprocess.run([CLI, *args], cwd=d, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    if r.returncode or expected not in r.stdout:
        raise RuntimeError(f"{args}: exit {r.returncode}, expected {expected!r}\n{r.stdout[-1800:]}")
    return round(time.monotonic() - start, 3)


def macro(d):
    # Exercise the bridge with a self-contained plugin. No npm, downloads or app sources needed.
    lib = "/root/.local/share/x86sim-dev/swift/usr/lib/swift/host"
    (d / "Plugin.swift").write_text('''import SwiftSyntax
import SwiftSyntaxBuilder
import SwiftSyntaxMacros
struct Answer: ExpressionMacro {
    static func expansion(of node: some FreestandingMacroExpansionSyntax,
                          in context: some MacroExpansionContext) throws -> ExprSyntax { "42" }
}
@main struct Plugin: CompilerPlugin { let providingMacros: [Macro.Type] = [Answer.self] }
''')
    check(d, "swiftc", "-swift-version", "5", "-module-name", "Example", "-parse-as-library",
          "-I", lib, "-L", lib, "-Xlinker", "-rpath", "-Xlinker", lib, "/pomekit/image/ModuleBridge.swift",
          "Plugin.swift", "-o", "plugin")
    (d / "Use.swift").write_text('''@freestanding(expression)
macro answer() -> Int = #externalMacro(module: "Example", type: "Answer")
print(#answer())
''')
    check(d, "swift", "-load-plugin-executable", f"{d}/plugin#Example", "Use.swift", expected="42")
    print(json.dumps({"swift_macro": "loaded a Linux plugin and expanded its expression"}), flush=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "App.swift").write_text('''import SwiftUI
@main struct Sample: App {
    var body: some Scene { WindowGroup { Text("PomeKit") } }
}
''')
        for name, code in TARGETS.items():
            seconds = check(d, "swiftc", "--platform", name, "-parse-as-library", "App.swift", "-o", name)
            actual, minimum, sdk = platform(d / name)
            if actual != code or minimum >> 16 != 27 or sdk >> 16 != 27:
                raise ValueError(f"{name}: unexpected platform, deployment target or SDK: {actual}, {minimum}, {sdk}")
            check(d, "inspect", name, expected=f'"platform": "{name}"')
            print(json.dumps({"platform": name, "id": actual, "seconds": seconds, "sdk": sdk}), flush=True)
        # A fixture for inspecting archives, deliberately unsigned and never installed.
        with zipfile.ZipFile(d / "Sample.ipa", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("Payload/Sample.app/Info.plist", plistlib.dumps(
                dict(CFBundleIdentifier="example.sample", CFBundleExecutable="Sample")))
            archive.write(d / "ios", "Payload/Sample.app/Sample")
        check(d, "inspect", "Sample.ipa", expected='"platform": "ios"')
        print(json.dumps({"ipa": "read iOS device target from an unsigned archive fixture"}), flush=True)
        check(d, "tool", "lldb", "--batch", "-o", "target create ios-simulator", "-o", "image list", expected="arm64")
        (d / "main.swift").write_text('print("debug output")\n')
        check(d, "swiftc", "-g", "main.swift", "-o", "hello")
        check(d, "tool", "lldb", "--batch", "-o", "settings set target.disable-aslr false",
              "-o", "breakpoint set --name main", "-o", "run", "-o", "continue", "./hello", expected="stop reason = breakpoint")
        print(json.dumps({"lldb": "stopped at main on Linux, loaded arm64 symbols"}), flush=True)
        macro(d)
        pkg = d / "Arithmetic"
        pkg.mkdir()
        check(pkg, "swift", "package", "init", "--type", "library")
        (pkg / "Sources/Arithmetic/Arithmetic.swift").write_text('public func add(_ x: Int) -> Int { x + 1 }\n')
        (pkg / "Tests/ArithmeticTests/ArithmeticTests.swift").write_text('''import Testing
@testable import Arithmetic
@Test func increment() { #expect(add(1) == 2) }
''')
        seconds = check(pkg, "swift", "test", "--enable-code-coverage", expected="Test increment() passed")
        coverage = next((pkg / ".build").rglob("codecov/Arithmetic.json"))
        if json.loads(coverage.read_text())["data"][0]["totals"]["lines"]["covered"] < 1:
            raise ValueError("empty Swift test coverage")
        print(json.dumps({"swift_test_s": seconds, "coverage": True}))


if __name__ == "__main__":
    main()
