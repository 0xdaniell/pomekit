# PomeKit

[![Tests](https://github.com/0xdaniell/pomekit/actions/workflows/test.yml/badge.svg)](https://github.com/0xdaniell/pomekit/actions/workflows/test.yml)

Build Apple software on x86-64 Linux. Run an iOS 27 app, read the screen, and drive it from the terminal. Give each worktree its own iPhone. No macOS guest, port allocation or permanent service is required.

<img align="right" width="160" alt="The sample SwiftUI counter after tapping Add" src="docs/images/tally.png">

```sh
pomekit new Tally && cd Tally
pomekit run
pomekit tap id:add
pomekit expect id:count --label "Count 1"
pomekit see --shot result.png
pomekit -p second run
pomekit test
pomekit ls --json
pomekit -p second down
pomekit down
```

In an **Expo or React Native** checkout run `pomekit run` from the app package. Metro supplies edits over a private socket. An Expo debug build can serve multiple worktrees when the native fingerprint matches. Use `pomekit run --release` to embed JavaScript in a Simulator build.

For **Swift** packages use `pomekit swift test --enable-code-coverage`. For an Apple target try `pomekit swiftc --platform macos -emit-object View.swift -o View.o`. These commands do not boot a phone. See [platforms and tools](docs/workflows.md) for the distinction between compiling, linking, running and distributing.

## Install

Use Python 3.12+, Git, curl and rootless Docker with overlay volumes and memory limits. The phone needs a Vulkan GPU accessible at `/dev/dri/renderD128`. An Intel integrated GPU has been tested. Plan for at least 16 GiB RAM and generous SSD space. Allow for temporary archives and extracted SDKs to coexist during setup. See [storage measurements](bench/README.md#storage).

Download [Xcode 27.3 from Apple](https://developer.apple.com/download/all/) yourself. Check the [applicable agreements](DISCLAIMER.md) first. No Apple software or credentials are included.

```sh
git clone https://github.com/0xdaniell/pomekit
cd pomekit
./pomekit doctor
./install --xip ~/Downloads/Xcode_27.3.xip --skill-dir ~/.agents/skills
python3 tests/e2e.py
python3 tests/toolchain.py
```

Before setup, `doctor` reports a missing phone image and toolchain. Omit `--xip` for prebuilt arm64 Simulator apps only. Omit `--skill-dir` to skip the [agent skill](skills/ios/SKILL.md). The installer links the CLI into `~/.local/bin` and refuses to replace unrelated files. Keep the checkout. To update, run `git pull --ff-only` and repeat the installation command. An interrupted runtime download resumes when you retry.

## Everyday commands

| Goal | Command |
|---|---|
| Open another project | `pomekit run path/to/app` |
| Try the full service profile | `pomekit -p services run --full` |
| Rebuild the native app | `pomekit run --force` |
| Watch or control a phone locally | `pomekit view` |
| Reach a development server from the phone | `pomekit port 3000` |
| Record a five-second interaction | `pomekit record flow.mp4 5` |
| Inspect live threads and resume the app | `pomekit debug --batch -o 'thread list' -o 'process detach'` |
| Inspect an executable or IPA | `pomekit inspect Sample.ipa` |
| Sample phone resources | `pomekit profile 10` |
| Inspect failures | `pomekit logs`, `pomekit logs metro`, `pomekit logs build` |
| List available SDKs | `pomekit platforms` |
| Remove reusable build outputs | `pomekit gc --all` |

Each phone has private processes, app state and loopback. Phones exit after 30 minutes without commands by default. Memory pressure can end one sooner. Agents sharing a cache must trust one another and the code they build.

## Configuration

`pomekit config` prints effective values. Set an absolute data path before installing if the default `~/.local/share/pomekit` is unsuitable. Environment variables override the optional `~/.config/pomekit/config.toml` file. `POMEKIT_CONFIG` selects a different file.

```toml
builds = 2
jobs = 8
idle = 1800
network = "bridge"
```

| Variable | Purpose |
|---|---|
| `POMEKIT_HOME` | Data directory, also configurable as `home` |
| `POMEKIT_BUILDS`, `POMEKIT_JOBS` | Simultaneous builds and jobs per native build. Use consistent values across agents. |
| `POMEKIT_IDLE`, `POMEKIT_NETWORK` | Seconds before idle exit and phone network mode, either `bridge` or `none` |
| `POMEKIT_PHONE` | Phone selector for one shell, also available as `-p NAME` |
| `POMEKIT_DOWNLOADS` | Optional separate disk for the resumable runtime archive during setup |
| `POMEKIT_BIN` | Directory for the installer’s command link |

## How it works

The [architecture](docs/architecture.md) explains the toolchain, isolation and cache limits. The [benchmarks](bench/README.md) cover concurrency, input, full-resolution motion and failure cases. The iPhone 17 Pro is the runtime target. Desktop apps, Xcode’s GUI, device services, App Store signing and distribution need separate validation or other infrastructure.

PomeKit uses [x86Sim](https://github.com/x86sim/x86sim) and [these projects](docs/credits.md). Its own code and documents use the [PolyForm Noncommercial License 1.0.0](LICENSE). See [contributing](.github/CONTRIBUTING.md) and the [disclaimer](DISCLAIMER.md).
