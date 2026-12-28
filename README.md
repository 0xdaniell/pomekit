# PomeKit

[![Tests](https://github.com/0xdaniell/pomekit/actions/workflows/test.yml/badge.svg)](https://github.com/0xdaniell/pomekit/actions/workflows/test.yml)

PomeKit gives each Linux worktree its own disposable iPhone and Metro server. It installs [x86Sim](https://github.com/x86sim/x86sim), shares native builds where safe, and limits the memory and disk used by concurrent sessions. x86Sim provides the simulator, project generator, app builder, debugger and UI actions. Agents can use x86Sim’s own CLI or MCP directly when they don’t need isolated workspaces.

<img align="right" width="160" alt="The Tally test fixture after tapping Add" src="docs/images/tally.png">

```sh
pomekit new Hello && cd Hello
pomekit run
pomekit see --shot result.png
pomekit -p second run
pomekit ls --json
pomekit -p second down
pomekit down
```

Version 0.2 delegates `new` to `x86sim dev new`. This creates a SwiftUI package with xtool. The hosted XCTest example in the picture lives in [tests/Tally](tests/Tally). Run `python3 tests/e2e.py` from this repository to try it on two phones. For binary metadata, [use LLVM](docs/workflows.md#signing-and-distribution) in place of the former `inspect` JSON command.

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
| Read Mach-O load commands | `pomekit tool llvm-objdump --macho --private-headers Sample` |
| List x86Sim actions on this phone | `pomekit x --help` |
| Sample phone resources | `pomekit profile 10` |
| Inspect failures | `pomekit logs`, `pomekit logs metro`, `pomekit logs build` |
| List available SDKs | `pomekit platforms` |
| Remove reusable build outputs | `pomekit gc --all` |

Each phone has private processes, app state and loopback. Phones exit after 30 minutes without commands by default. Memory pressure can end one sooner. Agents sharing a cache must trust one another and the code they build.

## x86Sim MCP

Register a local stdio server named `x86sim` with the absolute path from `command -v pomekit` and the single argument `mcp`. In T3 Code use the environment's MCP server settings. Leave eager startup off. The [iOS skill](skills/ios/SKILL.md) covers device selection and interaction. Ask the agent explicitly to use x86Sim through MCP when its host defaults to the Device panel.

Run `pomekit prepare` in the app directory. It accepts the same flags as `run` and stops after installation. For a phone without an app, use `pomekit up --mcp`. Use the returned `phone` and `bundle_id` with `app_launch`, then pass the same `phone` to `snapshot`, `tap`, `expect` or `screenshot`. The ID expires with that boot. Use the separate `name` with `pomekit -p NAME view` for a loopback browser viewer or `pomekit -p NAME down` to discard the phone. T3's Device panel is independent.

With `T3CODE_THREAD_ID` set, both preparation commands default to a separate phone per thread and checkout. Explicit `-p NAME` or `POMEKIT_PHONE` takes precedence. Other clients sharing a checkout should choose distinct names. MCP discovery starts no phones. See [how calls are routed](docs/architecture.md#routing-mcp-calls) and [the two-phone test](tests/mcp_e2e.py).

### Screen recording over MCP

Call `sim_record_video` with the same `phone` as your other actions. For a five-second clip pass `secs=5`. To record an interaction, use `action=start` with an optional `max_secs` (default 300), perform the actions, then use `action=stop`. Check progress with `action=status`. Send these as separate calls outside `batch`.

The result gives an absolute host path. Copy the finished MP4 within 24 hours if you want to keep it. The default is native-resolution H.264 with the screen's actual timestamps. A static screen produces few frames. See [checking motion](bench/README.md#recorded-motion) to measure fresh updates during scrolling.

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
