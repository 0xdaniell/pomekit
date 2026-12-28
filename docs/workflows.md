# From source to a tested build

Choose a path by the artifact you need. Run `pomekit doctor` to check the host and `pomekit platforms` to check SDK availability. A platform appearing in that list only confirms the SDK directory exists.

## Swift and SwiftUI

```sh
pomekit swift --version
pomekit swift build
pomekit swift test --enable-code-coverage
pomekit tool llvm-cov report .build/debug/ExamplePackageTests.xctest \
  -instr-profile .build/debug/codecov/default.profdata
pomekit tool lldb --batch -o 'settings set target.disable-aslr false' \
  -o 'breakpoint set --name main' -o run -o continue .build/debug/Example
```

The SwiftPM commands build Linux products. Replace the example names with those of your package. Source breakpoints and coverage apply to that host build. Use `pomekit test` for supported XCTest and Swift Testing targets running inside iOS. The two environments can differ in available modules, platform checks, paths and behavior.

Start with `pomekit new Hello && cd Hello`. The generated xtool project has no hosted test target. Use `pomekit run` inside it. For an example with hosted tests, copy [Tally](../tests/Tally) into a scratch directory and run `pomekit test` inside the copy. In an existing iOS project run `pomekit build` to get an arm64 Simulator application. `pomekit run` also boots a phone, installs and opens the app, then prints an accessibility snapshot. `pomekit logs build` gives the complete build log. Xcode projects with custom shell phases, private tools or unsupported plugins may need additional work.

## Building for other targets

Save this as `App.swift` in an empty directory.

```swift
import SwiftUI
@main struct Sample: App {
    var body: some Scene { WindowGroup { Text("Hello from Linux") } }
}
```

```sh
pomekit swiftc --platform macos -parse-as-library App.swift -o Sample
pomekit tool llvm-objdump --macho --private-headers Sample
pomekit tool lldb --batch -o 'target create Sample' -o 'image list'
```

The driver selects the matching arm64 target, Darwin resource directory, shims and SDK linker. With Xcode 27.3, the target minimum is 27.0. `tests/toolchain.py` links the example for every target and checks the actual Mach-O platform, CPU type, deployment target and SDK. It also exercises a Linux Swift package, coverage and LLDB.

| CLI targets | What the included test covers | Runtime |
|---|---|---|
| `ios-simulator` | SwiftUI compile and link | iPhone 17 Pro, iOS 27.2 via the app build path |
| `ios` | SwiftUI compile and link for a device | Physical device installation unverified |
| `macos` | SwiftUI compile and link | Requires a separate macOS environment |
| `tvos`, `tvos-simulator` | SwiftUI compile and link | Unverified |
| `watchos`, `watchos-simulator` | SwiftUI compile and link | Unverified |
| `visionos`, `visionos-simulator` | SwiftUI compile and link | Unverified |

A standalone Mach-O lacks the bundle, resources, entitlements and deployment setup of a complete app. A simple view exercises only a small fraction of SwiftUI. Test your actual module imports, macros and build phases. The direct compiler accepts files inside the mounted project and writes outputs there.

## Expo and React Native

Work from the package containing the app. Install dependencies using the repository's package manager and lockfile. The CLI can install missing dependencies, which can change the checkout. For managed Expo, leave generated iOS files out of the working tree. Prebuild runs in an overlay. A tracked native project takes precedence.

```sh
pomekit run
pomekit see --shot before.png
pomekit tap "Settings"
pomekit expect "Appearance" --timeout 10
pomekit profile 5
pomekit down
```

Use separate worktrees for separate edits. Named phones in one checkout share its Metro session. Debug JS changes use Fast Refresh. Native dependencies need a new build. For release-mode Simulator testing run `pomekit run --release`. See [the architecture notes](architecture.md#builds-and-reuse) for the copied-binary SDK adjustment applied to older Expo apps.

For Expo releases that bundle a macOS-only Swift macro executable with sources, PomeKit builds the plugin for Linux using the toolchain’s SwiftSyntax libraries. This runs in the build overlay and leaves the checkout’s package files intact. Keep these packages inside the checkout. The adapter uses the toolchain’s private compiler plugin interface, so recheck expansion after a toolchain upgrade.

## Live debugging

After `pomekit run`, inspect the app and resume it in one command.

```sh
pomekit debug --batch -o 'thread list' -o 'thread backtrace -c 3' -o 'process detach'
```

The default uses minimal in-memory system symbols because the debugger cannot see a local dyld cache. A full read can exhaust the phone’s memory. The end-to-end test verifies attach, stack frames, detach and interaction after resume. Expect incomplete system symbols. LLDB warns that stepping through Objective-C dispatch is unavailable. Swift expressions and source-level stepping remain unverified.

## Profiling and automation

- `pomekit ls --json` samples running phones and reports estimated room. `pomekit profile 10` records CPU cores consumed over ten seconds, an end-of-window memory sample, visible render and compute engine time, GPU residency, and per-device block I/O deltas. CPU and memory cover the entire phone. Kernel counters can be missing or report zero. Stacked block devices may double-count bytes. Do not sum them. The separate `task_io` counters measure bytes returned by read and write calls in visible processes present at both ends of the sample. These can include sockets and cache hits. An empty `io_bytes` object means no block device counters were visible.
- `pomekit see --shot frame.png` reads the accessibility tree and the 3× image concurrently. A moving screen can change between the two reads. Add `--json` for machine-readable output. Specific assertions such as `pomekit expect id:count --label "Count 1"` distinguish a loaded app from a splash or error screen. Reread the tree when a reference expires.
- `pomekit x --help` describes the underlying phone actions. Use [GlassBench](../bench/README.md) for full-resolution frame and input timing. Hardware performance, Instruments traces, and interactive Xcode previews are outside these checks.

## Signing and distribution

Use `pomekit tool llvm-objdump --macho --private-headers Sample` on an executable in the current project. Read `LC_BUILD_VERSION` for platform and SDK. For an IPA use `unzip -Z1 Sample.ipa` to locate the top-level app and its embedded profile, then extract the executable named by its Info.plist into a temporary project directory. Version 0.2 drops the archive inspector and its JSON format. A signature load command or embedded profile alone cannot establish signing identity or eligibility for distribution. A Simulator product is unsuitable for a device or TestFlight even if the linker emitted an ad hoc signature.

[xtool](https://github.com/xtool-org/xtool) and [x86Sim's device path](https://github.com/x86sim/x86sim/tree/main/tools/launcher/core/src/dev/device) have device installation workflows. They need separately authorized hardware, profiles and account access. PomeKit does not mount USB devices, manage Apple accounts or request signing material. For release delivery use a trusted signing environment and follow [Apple's upload guide](https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds/). Expo teams can keep their existing [EAS build workflow](https://docs.expo.dev/build/introduction/). Keep private keys and signed artifacts out of shared phone images and CI logs.
