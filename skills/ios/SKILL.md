---
name: ios
description: Use PomeKit to build and test Swift, Expo and React Native apps on Linux. Use x86Sim MCP in T3 Code, isolate iOS 27 devices and Metro, and diagnose build or launch failures.
---

# iPhones on Linux

Run commands in the app package. Each checkout gets its own phone and Metro socket. Use `pomekit doctor` for setup problems, `pomekit build` for a Simulator product and `pomekit test` for iOS tests. Start a SwiftUI package with `pomekit new Hello` (x86Sim’s xtool template).

## T3 Code and x86Sim MCP

Follow the host's device instructions. T3 normally uses the Device panel for interaction. Its Linux device list may have no iOS simulator. When the user asks to use x86Sim through MCP and the session permits that route, use the `x86sim` tools. This connection does not add a Device panel entry. If the tools are missing, report that and stick to builds and project tests. A running session may need a fresh tool catalog.

1. In the app package run `pomekit prepare`. It builds, boots, connects Metro when needed and installs without launching. To boot without an app use `pomekit up --mcp`. Both return JSON. Keep `phone` for MCP, `name` for the CLI and `bundle_id` for the app. A T3 thread ID scopes the default phone to that thread and checkout. For multiple phones or when the thread ID is absent, use distinct `-p NAME` selectors.
2. Pass the returned `phone` on **every** call. Use `app_launch` with `bundle_id`, then `wait_for` on an app-specific target. Prefer `snapshot` and stable IDs like `id:add`. Check the result with `expect`. Use `screenshot` for layout (inline image, `scale=1` for full resolution). Use `batch` for a known sequence, with one phone on the outer call only. Check `app_state` and `app_logs` on a launch failure.
3. For a live view on request, run `pomekit -p NAME view` with the returned `name`. The URL is local to the Linux host. Keep it private. For logs use `pomekit -p NAME logs`. Repeat preparation after a native edit. If the device ended, use the new ID, even if the name stayed the same.
4. Finish with `pomekit -p NAME down` for your own device. Disconnecting MCP leaves the phone available until you stop it or the idle or pressure limit applies.

### Record through MCP

Call `sim_record_video` with `phone` and `secs=5` for a timed clip. For interaction, call it with `action=start` and optional `max_secs` (up to 300), drive that same phone, then call it with `action=stop`. Use `action=status` to check progress. Keep recording calls outside `batch`. The server chooses the path. Use the returned absolute host path after completion. Copy clips you want to keep within 24 hours. The MP4 preserves native pixels and display timestamps. To judge smoothness check for distinct frames during real motion.

## Direct CLI workflow

- `pomekit run` builds, boots, connects Metro for debug JS apps, installs and opens the app. Check an app-specific element before declaring success. Use `pomekit run --force` if a cached product is suspect.
- x86Sim handles UI actions. Use `pomekit x --help` and `pomekit x COMMAND --help` on the selected phone. Prefer stable test IDs, for example `pomekit tap id:add` followed by `pomekit expect id:count --label "Count 1" --timeout 5`. A ref such as `@e12` can expire after a transition.
- After a JS edit verify the changed control. If Fast Refresh leaves a stale tab, check `pomekit logs metro`, run `pomekit relaunch` and repeat the assertion. Run `pomekit run` after native changes.
- `pomekit see --shot frame.png` captures text and pixels concurrently. Wait for a unique destination element first. Inspect the image for layout. Use `pomekit record flow.mp4 6` during motion.
- Use `pomekit port 3000` for a backend on this machine. `pomekit save NAME` and `pomekit run --from NAME` reuse a prepared image. Treat it as sensitive.

## When it goes wrong

- A build error is printed with its place. The whole log: `pomekit logs build`.
- A red screen or nothing: `pomekit logs metro`, then `pomekit logs` (the app's log and last crash with symbols).
- `no iPhone here`: the message says why it ended. `pomekit run` starts a new one.
- `no room for another iPhone`: `pomekit ls` shows them all. End only your own.
- Anything about the machine: `pomekit doctor`.

## Several iPhones

Use `pomekit -p NAME COMMAND` (or `POMEKIT_PHONE=NAME`) for another iPhone in the same checkout. Try `pomekit -p dark run`. These phones have independent storage and loopback networking. They share Metro and the built app. Budget roughly 2 GiB per active phone plus room for builds and Metro. Check `pomekit ls --json` before starting several. Its room estimate changes with other work. Prefer four or fewer for sustained motion checks on the benchmark machine. Eight completed short tests but lost a phone under sustained load. Verify each action and reduce the count if a phone exits under pressure.

End yours with `pomekit down` and `pomekit -p NAME down`. A phone idle for 30 minutes ends by itself. Host memory pressure can end one sooner. Use `pomekit save --delete NAME` when you no longer need a saved image. Saved images may include credentials. Never end another agent’s phone or prune shared caches to make room.

For apps that depend on additional services, try `pomekit -p services run --full`. It requests the full upstream job list and widgets. Allow 5 GiB per starting full phone, with a 6 GiB hard limit. Check the actual behavior in the app. The presence of a process alone cannot verify a Live Activity or widget. Use `pomekit -p services down` afterward.

## Tests and releases

- `pomekit run --release`: a release build for the Simulator with embedded JavaScript and no Metro. Use it to judge animations. Device signing and real-hardware performance still need separate checks.
- Run supported Xcode project or Swift package tests with `pomekit test [--only-testing TARGET/CLASS/TEST]`. In a package, test a target without `@main`: put the logic in one of its own.

## What it can't do

Use a real iPhone to verify remote push from Apple's servers, iCloud, Apple Pay, StoreKit purchases, the camera, Bluetooth, NFC, thermal and battery behaviour, how fast the app is on a real chip. macOS apps don't run. Widgets and Live Activities are off by default to save memory.

## Compiler, debugger and performance

- Run `pomekit profile 5` during an interaction for container counters and `pomekit ls --json` for fleet capacity. Full-resolution frame tests live in the repository under `bench/`.
- Run `pomekit swift test --enable-code-coverage` for Linux package tests and `pomekit test` for iOS tests. Inspect a running iOS app with `pomekit debug --batch -o 'thread list' -o 'process detach'`. Detach to resume the app. Debug a Linux executable with `pomekit tool lldb`.
- `pomekit platforms` shows Apple SDKs. `pomekit swiftc --platform macos -emit-object View.swift -o View.o` cross-compiles without booting a phone. Read the platform with `pomekit tool llvm-objdump --macho --private-headers Sample`. Compilation alone does not establish that an app runs or can ship.
