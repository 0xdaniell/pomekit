---
name: ios
description: Build, run, drive and check iOS apps on this Linux machine with the `pomekit` command - Expo, React Native, Swift, SwiftUI, Xcode projects. Every checkout gets its own iPhone (iOS 27) in seconds; no Mac is involved. Use whenever an iOS app has to be built or running - "run it on iPhone", "open the simulator", screenshots, tapping through a flow, recording an animation, deep links, crashes, Swift compile errors, XCTest, several iPhones at once. After every change to what a screen shows or how it moves, use it to see the change running.
---

# iPhones on Linux

Run everything from the app's folder. Each checkout (worktree) has an iPhone of its own, and commands find it by the folder.

```sh
pomekit run          # build what changed, start the iPhone and Metro, install, open, print the screen
pomekit tap "Save"   # the answer is the screen after the tap
pomekit down         # when you are done
```

Run `pomekit doctor` for setup problems. First builds can take minutes. Expo debug worktrees with the same native fingerprint can reuse the built app. Use `pomekit run` after a native change or Swift edit. Use `pomekit run --force` if a cached product is suspect.

After a JS/TS edit, check the changed control with `pomekit expect id:title --label "New title" --timeout 5`. Without an ID, try `pomekit expect "New title" --label "New title" --timeout 5` and confirm the role and location. `wait-for` can match text elsewhere. Native tabs can stay stale after Fast Refresh. Check `pomekit logs metro`, run `pomekit relaunch` and repeat the assertion before rebuilding.

## Look and act

- `pomekit see` is the screen as text, each element with a ref. An action can return while the previous screen is still visible. For a transition, wait for an identifier unique to the destination. A substring can also match the button you just tapped.
- Targets: `@e12` (a ref from the current screen), `"Label"`, `id:TESTID`. Give the controls you add a `testID` / `accessibilityIdentifier`.
- `tap`, `long-press`, `type "text" [--submit]`, `fill "Email=a@b.c" "Password=x" --submit-tap "Sign in"`, `set-value "Volume" 75%`, `swipe up|down|left|right|back`, `scroll-to "Label"`, `drag FROM TO`, `press home`, `open myapp://settings`.
- `--after diff` on an action prints only what changed.
- Check, don't eyeball: `pomekit expect "Total" --contains "42" --timeout 5`, `pomekit wait-for "Saved"`, `pomekit wait-for "Spinner" --gone`. Exit code 1 when it isn't so.
- `pomekit see --shot x.png` captures text and pixels concurrently. During a transition they can come from different frames. After a destination assertion use `pomekit x wait still 5` on a static screen, then check the screenshot. Use `pomekit shot x.png` for pixels alone. Use `pomekit shot x.png --marks` for a full-resolution image labeled with refs. Inspect the image for contrast and layout even when assertions pass.
- `pomekit record x.mp4 6 &`, act, `wait`: for anything that moves.
- `pomekit x ax-audit`: missing labels, small targets, contrast, clipped text.

## Set the scene

`pomekit x ui appearance dark`, `x ui content_size accessibility-large`, `x status_bar override --time 9:41`, `x location set 48.85,2.29`, `x push BUNDLE payload.json`, `x privacy grant camera BUNDLE`, `x locale --language he`. `pomekit x --help` lists everything; `pomekit x COMMAND --help` explains one.

A state that is long to reach (signed in, data filled): get there once, `pomekit save NAME`, then `pomekit run --from NAME` starts any number of phones there.

A backend on this machine: `pomekit port 3000` makes the phone's `localhost:3000` this machine's.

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

- Run `pomekit see --shot /absolute/path.png` for an accessibility snapshot and image together. Check an app-specific element before calling a launch successful.
- Run `pomekit profile 5` during an interaction for container counters and `pomekit ls --json` for fleet capacity. Full-resolution frame tests live in the repository under `bench/`.
- Run `pomekit swift test --enable-code-coverage` for Linux package tests and `pomekit test` for iOS tests. Inspect a running iOS app with `pomekit debug --batch -o 'thread list' -o 'process detach'`. Detach to resume the app. Debug a Linux executable with `pomekit tool lldb`.
- `pomekit platforms` shows Apple SDKs. `pomekit swiftc --platform macos -emit-object View.swift -o View.o` cross-compiles without booting a phone. `pomekit inspect` reports the actual platform in a linked executable. Compilation alone does not establish that an app runs or can ship.
