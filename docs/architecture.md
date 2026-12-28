# PomeKit architecture

```text
checkout ── overlay ──► build container ──► shared app products ────┐
    │                                                             ▼
    └──── Metro ──► Unix socket ──► phone's localhost:8081 ──► iOS app
                                                                  │
                    host GPU ◄── Vulkan ◄── translated Metal ◄────┘
```

[x86Sim](https://github.com/x86sim/x86sim) runs Apple's arm64 Simulator programs on an x86-64 Linux host. Darling supplies the Darwin system interface, dynarmic translates code and metal2vulkan submits graphics work to Vulkan. PomeKit manages installation, builds, phone isolation, resource limits and the command-line workflow. The [benchmark guide](../bench/README.md) describes what was measured.

## What belongs here

x86Sim owns device commands and MCP. PomeKit passes through actions, standard input and exit status to the selected phone. `pomekit x COMMAND` resolves name collisions. Project creation and builds use `x86sim dev` inside the compiler image. Direct actions skip the Git lookup for the shared build cache.

Keep changes that apply to a single normal x86Sim installation upstream. [Metro root checks](https://github.com/x86sim/x86sim/pull/1047) prevent reuse across projects. Concurrent sessions still require separate listeners. [Linux Expo plugins](https://github.com/x86sim/x86sim/pull/1049) can replace [the local bridge](../image/expo-plugin) once a pinned release includes the fix and passes the affected app builds without the bridge. [Checking process survival](https://github.com/x86sim/x86sim/pull/1050) is useful alongside the foreground bundle and screen checks in `run`.

## Routing MCP calls

[The stdio adapter](../mcp_server.py) asks the pinned x86Sim executable for its tool schemas at initialization. Discovery requires neither a checkout nor a running container. It exposes a subset for active phones. Build, install, boot and teardown stay with the CLI. This keeps the SDK outside the phone and preserves the same resource limits and Metro connections.

`prepare` and `up --mcp` return the first 16 hex digits of a Docker container ID. Every tool call requires that handle. On first use the adapter resolves a single live container with the phone label and expected name, then uses the full immutable ID for `docker exec -i … x86sim mcp`. One connection per active phone keeps x86Sim's element references and lets it handle actions, cancellation and images. The adapter rewrites the target to the phone's internal name. A batch cannot change devices or invoke hidden tools. Each call updates the same idle timer as the CLI.

A reused name cannot redirect a pending action to a new phone. Handles help cooperating clients avoid mistakes. Everyone with access to the same Docker daemon can inspect container IDs and control these phones. Keep the server private. A client disconnect closes its pipes. The phone can still serve the CLI or reconnect until its usual teardown.

### Recording files

x86Sim owns `sim_record_video`, its per-phone recorder and its timer. PomeKit supplies a random filename in a separate per-boot directory under `net/shared`. The client cannot set a path or record inside a batch. Responses translate the generated name into the same absolute host path in both the text and structured results. Recording state stays with the phone across MCP reconnects. The directory survives phone teardown and is eligible for the usual cleanup after 24 hours without new files. Copy recordings you need to retain. Other phones using this shared cache can read them.

For the MCP process only, [the FFmpeg wrapper](../image/record/ffmpeg) limits startup probing and software H.264 threads within the phone's CPU quota, and sets CRF 18. It preserves the upstream timestamps, pixel dimensions and variable cadence. The capture is compressed. A recorder reporting zero lost frames can still show an app or compositor stall. [The motion check](../bench/README.md#recorded-motion) measures what made it to the file.

## Two independent execution paths

The CLI resolves configuration and the project root. Host commands such as `platforms` need neither a simulator nor a build. Direct Swift commands use the Linux compiler in [the development image](../image/Dockerfile). [The compiler driver](../image/compiler) selects an Apple SDK, Darwin resources, Swift shims and an SDK-aware Mach-O linker when given a target. It mounts the current project at its original path, so source diagnostics and debugger locations stay valid. These commands write artifacts in the project as the underlying tools normally do.

For iOS integration tests and app workflows, a separate build container compiles the project on a writable overlay. The resulting app or test product crosses the boundary into a phone through a read-only mount. The phone never needs a writable SDK. Phone setup and SDK setup run in sequence to limit peak scratch usage. The CLI has no package dependencies outside the Python standard library.

## A phone is a disposable container

During setup, PomeKit boots an iPhone 17 Pro and commits its initialized filesystem as `pomekit:phone`. Each later phone starts from that image. The runtime, toolkit, test frameworks and translated code are shared read-only. Each phone gets a writable layer, private processes and its own network namespace. The frame ring lives on tmpfs to avoid disk writeback stalls.

The container runs as an ordinary user without Linux capabilities. The seccomp profile allows the personality setting required for sharing translated code. A low host inotify limit disables creating watchers inside phones and build containers. On the measured machine a single phone could consume about 70 of 128 instances available to the user. This may affect apps that watch files. Metro runs separately.

The default profile skips additional background services listed in `DROP` in [pomekit](../pomekit), including wallpaper, Wallet and watch-related services. `--slim` requests a smaller upstream job list. `--full` starts with the full upstream job list, requests widgets and omits PomeKit's extra drop list. These settings affect the next boot. Use a different phone name to compare modes without replacing a running phone. Availability still depends on the backend and framework support. Apps needing omitted services may behave differently. Saved phones created with `pomekit save NAME` are persistent Docker images that can contain signed-in app data. Remove them explicitly with `pomekit save --delete NAME`.

## Admission and recovery

A host lock serializes admission. Requests for the same phone also share a boot lock. The caller waits until the supervisor sees a home screen with icons. A timeout waiting for shellspawn or a launchd_sim signal 11 before the home screen gets one retry with a fresh container under the same phone’s boot lock. The first failure is printed even if recovery succeeds. Other errors go directly to the caller. Admission reserves 2000 MiB per starting standard or slim phone, 5120 MiB per starting full phone and 6144 MiB for the host. The room estimate in `pomekit ls` is for standard phones. When the 10-second full memory stall average exceeds 5%, a new phone or native build waits up to 30 seconds for recovery before checking capacity again. An existing phone stays accessible during this wait. Each phone has an elevated OOM score. Standard and slim phones have a 4 GiB hard limit. The full profile has a 6 GiB limit because extra services can push an app past 4 GiB and return the phone to the home screen. The CLI checks the foreground bundle after launch and reports a mismatch. These safeguards reduce risk. Several heavy apps and builds can still exhaust a shared host.

[The supervisor](../image/supervise.py) checks for inactivity and pressure every second. The least recently used live phone exits when available memory drops below 4096 MiB or sustained full memory stalls reach 15%. Below 2048 MiB all phones can exit. Idle phones exit after 30 minutes by default. The next command can report the recorded reason.

The host keeps `net/` private. Its `shared/` subdirectory is mounted as `/net` and must be listable by the unprivileged supervisor, which compares heartbeat and last-use timestamps. No host daemon or lease database is required. A container exiting releases the writable layer.

## Builds and reuse

1. The toolchain runs in rootless Docker. The Xcode archive supplies the SDK and test libraries. Setup records a digest of the archive and x86Sim version after installation. Identical files in the SDK copies are hard-linked.
2. The project appears at a stable path over an overlay. Generated iOS projects, Pods and compiler output stay outside the checkout. Installing missing JS dependencies and running Metro can write to the checkout. Run only projects you trust.
3. Worktrees of one project reuse compilation artifacts. For projects with inherited host ACLs, PomeKit stages affected asset catalogs inside the disposable overlay before running the asset compiler. This avoids copying unmapped user IDs through the rootless user namespace. Pod and dependency outputs are invalidated when the package manifests, locks or patches change. C, C++ and Objective-C use ccache. Swift uses the build system's incremental outputs.
4. Expo debug builds use the native fingerprint, so JS-only edits can reuse an app. Other builds use a conservative file-state key including size, modification and change timestamps. Tests cache the test product, including a hosted test manifest when present. Hosted tests invalidate the installed-app record.
5. By default two builds can run in parallel, with a 16 GiB cap per build. Same-project builds of a given kind serialize. A shared lock protects products during use. Setup and explicit garbage collection require exclusive access.

For older Expo apps lacking a scene lifecycle, iOS 27's launch checks caused a failure. [The build script](../image/build.sh) marks the copied Simulator executable of Expo versions below 58 as built with SDK 26.0 by editing its LC_BUILD_VERSION SDK field. This compatibility adjustment changes runtime behavior and has no place in a distribution build. The source project remains unchanged. The Swift Build wrapper runs commands directly inside the container because the image already supplies Bash as its shell.

## Disk and networking

The cache sweep retains recent build directories up to 24 GiB and finished applications up to 6 GiB. One oversized newest app can survive so it can be installed. ccache has an 8 GB target. npm, CocoaPods, SwiftPM and inactive Metro caches each get a 2 GiB threshold, checked at most once per hour after use. The thresholds apply during cleanup. A build in progress can temporarily exceed them. A partial build without a size record is measured on the next sweep. Files owned by container-only users are measured inside a rootless container. `pomekit gc --all` also discards reusable build and compiler caches when idle. It preserves the SDK, runtime, Xcode archive, worktree dependencies and saved phones.

Each checkout has one Metro server in a separate container. The CLI waits for the complete `packager-status:running` response. It forwards that socket to port 8081 inside each participating phone. It exits about a minute after the last phone stops using it. The host only opens a loopback listener for the optional viewer. These containers share a user's cache, application products and socket directory. They are intended for cooperating agents of one user. Do not rely on them for isolation between mutually untrusted tenants.

## Alternatives and limits

- We retained a pre-initialized image and read-only shared files. Putting multiple phones in one container shares loopback and couples failure and teardown. Freezing idle processes leaves memory allocated.
- The original screenshot analyzer processed whole PNGs. On identical synthetic 1206 × 2622 frames, the Python pipeline took 1033 ms, a [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) filter prototype 34.4 ms and C 30.5 ms, averaging two timed passes. A second filter fixture checked output equality. These are offline results. The current benchmark reads a small counter directly from the frame ring and avoids decoding screenshots in the measurement loop.
- A mirrored-buffer Metal compute self-test failed on this Intel GPU. Imported buffers worked for the tested applications. This leaves graphics correctness beyond the tested paths open. Neither GPU memory deduplication nor kernel same-page merging has a measured benefit here.
