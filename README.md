<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/hero-still.png">
    <img src="docs/images/hero.svg" alt="A penguin jumps on a branch. An apple, a pear and a quince drop from it, split open, and each has its own iPhone inside." width="320">
  </picture>
</p>

<h1 align="center">PomeKit</h1>

<p align="center">Build and run iPhone apps on Linux, with a separate, disposable iPhone simulator for every Git worktree. Made for people and coding agents working side by side.</p>

<p align="center">
  <a href="https://github.com/0xdaniell/pomekit/actions/workflows/test.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/0xdaniell/pomekit/test.yml?branch=main&label=tests"></a>
  <a href="#install"><img alt="Runs on x86-64 Linux" src="https://img.shields.io/badge/runs%20on-Linux%20x86--64-2a7fb8"></a>
  <a href="#what-it-cant-do"><img alt="Simulates an iPhone 17 Pro with iOS 27.2" src="https://img.shields.io/badge/iPhone%2017%20Pro-iOS%2027.2-2a7fb8"></a>
  <a href="LICENSE"><img alt="PolyForm Noncommercial license" src="https://img.shields.io/badge/license-noncommercial-2a7fb8"></a>
</p>

<p align="center">
  <a href="#install"><b>Install</b></a> · <a href="docs/commands.md">Commands</a> · <a href="docs/mcp.md">MCP for agents</a> · <a href="docs/architecture.md">How it works</a> · <a href="bench/README.md">Benchmarks</a>
</p>

When two agents share one simulator, they install over each other's app and tap on each other's screen. With PomeKit, `pomekit run` in any worktree builds the app there and opens it on a phone that belongs to that worktree alone. `pomekit down` throws the phone away.

- **Swift, SwiftUI, Expo and React Native.** JavaScript edits reach the phone through Fast Refresh.
- **Native builds are shared.** Expo worktrees with the same native code reuse one debug build.
- **Every screen comes back as text and as a picture**, so an agent can tap a button by its ID and check what happened.
- **Phones clean up after themselves.** They exit after 30 minutes without a command, or sooner when the computer runs short of memory.

## One app, two phones

Tally, a small counter, comes with the repository. Once PomeKit is installed, copy it out of the PomeKit folder and run it on two phones:

```sh
cp -r tests/Tally /tmp/Tally && cd /tmp/Tally
pomekit run                    # Count 0
pomekit tap id:add             # Count 1
pomekit -p second run          # Count 0
pomekit see --shot tally.png
pomekit -p second down
pomekit down
```

<img align="right" width="132" alt="The Tally example on the simulated iPhone, showing Count 1 above a blue Add button" src="docs/images/tally.png">

- `run` builds the app while the phone starts, opens it and prints what is on the screen.
- `tap` finds the button by its ID and prints the screen again, so you can see the count change.
- `-p second` names another phone for the same folder. It has its own storage, processes and network, so its count starts at zero. A different worktree gets its own phone without a name.
- `see --shot` prints the screen as text and saves it as a full-resolution picture. The one here is Tally after a tap, inside a drawn frame.

<br clear="right">

## Install

> [!WARNING]
> You download Xcode and iOS from Apple yourself, under Apple's terms. Those terms restrict where the software may be used, among them to Apple-branded computers, so using it on other hardware can breach them. Read the [disclaimer](DISCLAIMER.md) first.

You need:

- an x86-64 Linux computer with at least 16 GB of memory
- a GPU with Vulkan at `/dev/dri/renderD128`. Only Intel integrated graphics have been tested.
- [rootless Docker](https://docs.docker.com/engine/security/rootless/) with overlay volumes and memory limits, Python 3.12 or later, Git and curl
- [Xcode 27.3](https://developer.apple.com/download/all/) as the `.xip` file Apple provides
- plenty of space on an SSD. The data folder [measured about 45 GB](bench/README.md#storage) after use, and setup needs more while it unpacks.

```sh
git clone https://github.com/0xdaniell/pomekit
cd pomekit
./pomekit doctor
./install --xip ~/Downloads/Xcode_27.3.xip
```

Before the first installation, `doctor` marks the iPhone and the toolchain as missing. Anything else it marks `FIX` needs your attention. Setup then downloads iOS 27.2 from Apple (8.3 GB) and prepares it, which takes 15 to 40 minutes. Translating it for your processor, the first boot and the Swift toolchain take about half an hour more. An interrupted iOS download resumes when you run the command again.

The installer links `pomekit` into `~/.local/bin`, so keep the folder you cloned. To update, run `git pull --ff-only` there and repeat the `./install` command.

<details>
<summary>Install options and a full check</summary>

- Leave out `--xip` if you only want to run arm64 Simulator apps that are already built.
- Add `--skill-dir ~/.agents/skills` to give your coding agents the [iOS skill](skills/ios/SKILL.md).
- To keep the data on another disk, [set the folder](docs/commands.md#settings) before installing.
- `python3 tests/e2e.py` runs Tally on two phones, breaks it, fixes it and tests it. `python3 tests/toolchain.py` checks the compiler for each Apple platform.

</details>

## Use it on your app

| Your project | Start with |
|---|---|
| A new SwiftUI app | `pomekit new Hello && cd Hello`, then `pomekit run` |
| An Xcode project or a Swift package app | `pomekit run` in its folder, `pomekit test` for its iOS tests |
| Expo or React Native | `pomekit run` in the app's package. Add `--release` to run without Metro. |
| A Swift package without an app | `pomekit swift test`, which runs on Linux without a phone |

Then `pomekit see` reads the screen, `pomekit view` opens it in your browser and `pomekit record flow.mp4 5` films five seconds. The rest is in [commands and settings](docs/commands.md), and Swift coverage, debugging and other Apple platforms are in [workflows](docs/workflows.md).

## Let an agent drive the phone

An agent with a shell can use the same commands, and the [iOS skill](skills/ios/SKILL.md) teaches it how. For an agent that works through MCP, register `pomekit mcp` as a local server and run `pomekit prepare` in the app's folder. It prints the phone's ID, and every tap, screenshot and recording names that ID, so a call can't land on another agent's phone by mistake. [Set up MCP](docs/mcp.md)

## What is separate and what is shared

```mermaid
flowchart LR
  A[Worktree A] --> MA[Metro A] --> PA[iPhone A]
  B[Worktree B] --> MB[Metro B] --> PB[iPhone B]
  A --> N[Shared native build]
  B --> N
  N --> PA
  N --> PB
```

This is an Expo app whose two worktrees have the same native code. Metro is the server that sends each phone its JavaScript. If the native code differs, each worktree gets its own build. Every phone is a container, and inside it [x86Sim](https://github.com/x86sim/x86sim) runs Apple's iOS simulator. The app builder, the debugger and the taps are x86Sim's too, so if you don't need separate phones you can use it directly.

The separation prevents accidents between agents you trust. It is not a security boundary: they share build caches, and a project's build scripts run with access to them. [Read the architecture](docs/architecture.md)

## How many phones fit

Measured with an app that scrolls constantly at full resolution, on a 20-core Intel Core Ultra 7 265 with integrated graphics and 61 GB of memory:

| Phones | Memory per phone | New frames per second | Tap to screen |
|---:|---:|---:|---:|
| 1 | 1.8 GB | 59 | 32 ms |
| 2 | 1.9 GB | 60 | 42 ms |
| 4 | 2.0 GB | 54 | 63 ms |

Other work was running on the computer, so treat these as a guide. In an earlier test eight phones dropped to about 31 frames per second, and a longer run lost one to memory pressure. PomeKit refuses to start another phone when less than about 8 GB is available, and `pomekit ls` shows how many more fit. [See the benchmarks](bench/README.md)

## What it can't do

- It simulates one model, the iPhone 17 Pro. It doesn't run Mac apps or Xcode's own interface.
- It doesn't sign apps, install them on a real iPhone or upload them to the App Store. [What to use instead](docs/workflows.md#signing-and-distribution)
- Push from Apple's servers, iCloud, Apple Pay, purchases, the camera and Bluetooth need a real iPhone, and so does judging how fast an app really is.
- Widgets and Live Activities are off to save memory. `pomekit run --full` asks for them, but check that yours behave.
- Fast Refresh can leave a native tab showing the old text. `pomekit relaunch` opens the app again.
- Xcode projects with custom build phases or unusual plugins may need extra work.

## License

PomeKit's own code is free for noncommercial use under the [PolyForm Noncommercial License](LICENSE). It includes no Apple software and is not affiliated with Apple. It stands on [x86Sim and other open projects](docs/credits.md). Ideas, bug reports and pull requests are [welcome](.github/CONTRIBUTING.md).
