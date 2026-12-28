# Reproduce the measurements

## Full-resolution capture

Run `python3 bench/capture.py` after setup. It warms both paths on one stationary phone, alternates the order of 12 pairs and checks for the Settings icon, parseable accessibility JSON and a 1206 × 2622 PNG each time. Both paths invoke PomeKit on x86Sim 0.22.2. The combined command overlaps the two reads. It preserves all pixels and does not promise atomic capture during motion.

| Median command time | Separate `see --json` and `shot` | `see --json --shot` |
|---|---:|---:|
| [First run](results/capture.json) | 475 ms | 242 ms |
| [Repeat](results/capture-repeat.json) | 525 ms | 265 ms |

These are exploratory shared-host runs while installing build tools. The raw data includes load averages. Memory pressure prevented the first attempt at the repeat from starting a phone. The repeat above ran after recovery. Admission now waits briefly for a transient stall to pass before checking resources again.

## Recorded motion

1. Run `pomekit prepare --release` from `bench/GlassBench` on a fresh phone. In the x86Sim MCP server, call `app_launch` with the returned `phone` and `bundle_id`. Leave the black and white strip visible. Wait five seconds for motion to settle.
2. Call `sim_record_video` with that phone and `secs=10`. For an interaction run, use `action=start`, perform the actions and call `action=stop`. Keep the returned MP4. Record host load and any `lost_frames`. End the test phone with `pomekit -p NAME down`.
3. From the repository root, run `python3 bench/video.py /path/to/clip.mp4` with FFmpeg and ffprobe available. The checker requires 1206 × 2622. It decodes every frame with timing passthrough, reads GlassBench's 16-bit counter and divides the number of changes by the elapsed presentation time between the first and last frame. It reports repeats, skipped counter values and gaps. Only use this on continuously moving GlassBench clips. Static content should have a low frame rate.

## Concurrent phones on x86Sim 0.22.2

Run `python3 bench/fleet.py 1 2 4 --soak 60 --out /tmp/fleet.json` after setup. [Raw results](results/pomekit-fleet.json) from a shared 20-core Intel Core Ultra 7 265 with integrated graphics, rootless Docker, iOS 27.2 and the default service profile. Exploratory run at 1206 × 2622 pixels. The one-minute load average ranged from 5.3 to 8.6. This run did not isolate the effect of a backend upgrade.

| Phones | Settings task | MiB per phone | Idle cores | Moving cores | New frames/s | Tap to pixels | Taps seen |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 6.1 s | 1799 | 0.17 | 1.1 | 58.5 | 32 ms | 10/10 |
| 2 | 5.6 s | 1968 | 0.25 | 2.0 | 59.9 | 41.5 ms | 20/20 |
| 4 | 5.9 s | 2036 | 0.43 | 4.1 | 53.8 | 63.0 ms | 40/40 |

The Settings task opens About, verifies the iOS version and captures the screen. Memory is sampled afterwards and excludes reclaimable file cache. CPU counts are totals across phones. Moving cores, frame rate and tap latency come from GlassBench. Frame rate counts newly rendered frames. Task time, memory, frame rate and median tap latency are medians across phones. [Measurement code](frames.py) decodes a frame counter and a tap marker from the actual pixels.

Phones booted one at a time in 5.1–5.9 seconds. During the final minute with four moving apps, median frame rates per window ranged from 52.8 to 53.5 fps. The first attempt stopped before the first home screen when launchd_sim exited on signal 11. PomeKit now reports that startup failure and retries it once. The successful run was separate. Longer sessions and more phones remain sensitive to host pressure.

## Cached Expo launch

[Eight interleaved starts](results/metro.json) of the same debug build on x86Sim 0.22.2 took a median of **18.59 s** with a sequential start and **16.08 s** with Metro preparation overlapping the phone boot. The timer covered the entire `pomekit run` command through readable app content. This was one private app on a shared host, with a one-minute load average of 6.4–8.1 at launch. The sample is too small to predict another project's speedup.

To repeat on your own Expo app, populate its native cache once. Use a disposable checkout and two copies of this CLI. In the sequential copy of `cmd_run`, replace the three lines starting at `server = pool.submit(prepare_metro, c)` with these two lines, at the same indentation.

```python
up.result()
phone.link(8081, prepare_metro(c))
```

Use the unmodified CLI for the overlapping case. Alternate in the order in the data file. Start with a fresh phone and no Metro container for the checkout on every trial. After each run, confirm native reuse and an app-specific label in the returned screen. Run `pomekit down` and let Metro exit before the next trial. Keep the native, JavaScript and filesystem caches warm for both paths.

## Historical baseline

The historical results below are shared-host observations from 28 December 2026 on a 20-core Intel Core Ultra 7 265 with integrated graphics, 60.9 GiB RAM, a compressed SSD filesystem and rootless Docker. The pre-release implementation used x86Sim 0.22.1, Xcode 27.3's SDK and iOS 27.2 (24B8117). Count and workload matter more than the best single number. Use an idle machine and interleave alternatives for controlled comparisons.

## An application all the way through

Run from the repository root after setup. Put results outside the checkout so the files cannot invalidate a build.

```sh
out=$(mktemp -d)
python3 tests/e2e.py --artifacts "$out"
python3 bench/fleet.py 1 2 4 8 --soak 120 --out "$out/fleet.json"
python3 bench/fleet.py 4 --soak 300 --out "$out/stability.json"
```

The end-to-end check generates a SwiftUI app, increments a persistent counter, checks a second phone has independent storage, exercises a negative assertion, verifies screenshot dimensions and checks a visible blue button in a decoded video frame. It then introduces a compile error, verifies the path in the diagnostic, changes the button label, builds again, runs the test twice and reopens the app. A local run took 12.3 s for the first run, 6.8 s after the fix, 15.4 s for the first test and 6.6 s for the repeat. These are individual observations with an installed toolchain.

### Real projects

We ran two existing Expo apps from separate disposable checkouts with their dependencies installed. The projects and captures are private. To exercise the same path, substitute two projects you have permission to build. Run each once first to populate the compiler caches. Start the following from the repo root, in a shell with `pomekit` on PATH. Use two distinct projects and a fresh phone for each.

```sh
(cd "$APP_A" && time pomekit run --force) >"$out/a.log" 2>&1 & a=$!
(cd "$APP_B" && time pomekit run --force) >"$out/b.log" 2>&1 & b=$!
wait "$a" && wait "$b"
pomekit ls --json
# Check a unique, expected element inside each app. Tap through an actual screen.
(cd "$APP_A" && pomekit down)
(cd "$APP_B" && pomekit down)
```

| Debug project | Native build | Command to readable app screen |
|---|---:|---:|
| Expo 58 / React Native 0.88.1 | 54 s | 70.9 s |
| Expo 57 / React Native 0.86.3 | 61 s | 83.6 s |

We observed [two build containers concurrently](results/apps.json). Both screenshots were saved within 84.7 s including the sampling loop. Minimum host MemAvailable at two-second intervals was 25,858 MiB. Both apps responded to navigation. The older client needed the SDK compatibility adjustment described in the [architecture](../docs/architecture.md). Two later cached launches of the first app took 12.66 and 19.30 s. There was no matched serial run, so these results establish concurrency only.

To measure Fast Refresh, change a visible heading to new, unique text. Time from writing the file through `pomekit expect "$label" --label "$label" --timeout 12`. Check that the returned element is the heading in the expected position. This includes command startup and accessibility reporting. The first eight edits used `wait-for` with a separate label and location check and took a median 1280 ms. In a second series of eight interleaved edits, four `wait-for` calls took a median 1255 ms and four `expect` calls took 1128 ms. All 16 heading checks passed.

**A changed heading does not establish that a native tab refreshed.** An earlier tab edit was still missing after 30 s. A repeat with a common word matched a different heading in 0.47 s. We excluded this and an earlier false match in a paragraph. A fresh, unique tab label failed the exact check after 20 s. Running `pomekit relaunch` showed the correct selected button in 5.81 s. We verified it in both the returned screen and a screenshot.

## Fleet, motion and input

The [fleet runner](fleet.py) adds phones sequentially, reuses them at the next count, then does each phase in parallel. It stops its own phones in a finally block. At each count it samples idle CPU for ten seconds, opens Settings, taps General and About, checks the iOS version, and requests a screenshot on every phone. It then installs a release build of GlassBench and scrolls under Liquid Glass. No streaming viewer is connected.

[frames.py](frames.py) reads a 16-bit counter from the published 1206 × 2622 framebuffer. It counts unique updates over elapsed time including stalls. A touch goes to the input socket, and a marker flip in a subsequent frame ends the timer. It sends ten taps per device, separate from the 12-second frame-rate measurement. Summary fps and latencies are medians across phones. The p95 fields are medians of per-phone percentiles. Includes the app, simulator and graphics stack. Excludes a human's display, transport and browser.

| [Latest sweep](results/fleet.json) | FPS median / slowest | Tap p50 / p95 (ms) | Missing | Active CPU cores, total | Memory / phone (MiB) | GPU resident / phone (MiB) | Writable layer / phone (MiB) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 51.2 / 51.2 | 32 / 48 | 0/10 | 1.1 | 1735 | 235 | 115.4 |
| 2 | 55.3 / 51.1 | 50.5 / 54.5 | 0/20 | 2.1 | 1928 | 243 | 135.5 |
| 4 | 52.7 / 52.2 | 52 / 68 | 0/40 | 4.5 | 1975 | 243 | 134.3 |
| 8 | 31.1 / 27.3 | 106.5 / 120.5 | 0/80 | 8.9 | 1896 | 225 | 134.8 |

Memory is cgroup anonymous + shared + kernel memory after Settings. Docker SizeRw is the logical writable layer at the same point. CPU and DRM resident memory were sampled while scrolling. The iGPU uses system RAM, so adding its per-client counts to host memory would double count some pages. The JSON `gpu` field sums render and compute engine seconds per wall second and can exceed 1. It is not a utilization percentage. The I/O controller was unavailable inside these containers. We measured stalls and layer sizes, without claiming per-device disk throughput.

The [five-minute run with four phones](results/four.json) passed all four Settings tasks and all 40 taps. Over 25 successive 12-second windows after tapping, the median across phones ranged from 47.6 to 53.0 fps, with a median of 51.2 fps. Median memory per phone ranged from 2046 to 2076 MiB. These phones took 6.8–8.7 s each to start under heavier host load.

At eight phones, ten consecutive 12-second windows after tapping had a median of 27.4 fps, range 26.9–33.5. Median memory stayed between 2064 and 2086 MiB. For sustained motion checks on this machine, start with four phones. Check available memory and other workloads before increasing the count.

### Where it fails

- A [five-minute attempt with eight phones](results/eviction.json) lost one phone to memory pressure. The supervisor recorded 9678 MiB available and 16% full memory stalls. The runner exited with status 143 for an unknown reason. Seven phones required manual cleanup. The runner now stops its own peers on capture failure or SIGTERM and records the failure. Sending SIGTERM during two live captures removed both phones in 2.1 s. Benchmark phones also expire after 90 s without a heartbeat, so a dead runner cannot hold them for the usual 30 minutes.
- [Earlier pressure test](results/pressure.json) lost 2/80 taps at eight. Settings passed on 14/14, then only 15/16 with a median 24.7 s. Memory stalls made further testing unsafe. There is no passing 16-phone result.
- [Guarded run](results/guarded.json) lost 1/80 at eight. Settings passed 12/12 in 11.9 s median. The log refused another phone with 7991 MiB available and 8144 required. The older writer dropped that refusal from JSON when the count hadn't changed. Its soak also sampled three separated windows. Both issues are fixed.
- Current checks fail on a missing tap, invalid capture or failed task. An admission refusal before an explicitly requested count also exits nonzero. To probe the current host with lighter work, use `python3 bench/fleet.py 1 2 4 8 --no-scroll --max --out "$out/capacity.json"`. The optional extension adds two phones per step and stops at the guard or a failure. Do not disable memory protection to reproduce overload.

## What changed performance

### The framebuffer

In a [disk / tmpfs / tmpfs / disk trial](results/ring.json) on a busy host, storing the ring in memory yielded 51.6 and 56.4 fps with 0/40 misses. On disk the results were 14.8 and 21.6 fps with 11/40 misses. The longest disk gap was 2.66 s. Even the memory-backed runs missed the original smoothness targets. This trial predates the current container layout. Current phones always put the frame ring on tmpfs.

### Agent command overhead

We compared command wall times on the same two live phones. Each arm was warmed once. `ls --json` checked both CPU and memory readings. `test` checked the test name and success marker. The baseline used Docker's stats stream and rebuilt hosted tests even when inputs were unchanged. The new path samples local cgroups over a single 120 ms interval, falls back to Docker when needed and reuses the actual test product.

| Paired series | List baseline / new | Repeated test baseline / new |
|---|---:|---:|
| [Initial](results/commands-initial.jsonl) | 1.897 / 0.222 s | 9.492 / 6.961 s |
| [After cleanup changes](results/commands-repeat.jsonl) | 1.892 / 0.225 s | 8.581 / 7.138 s |
| [Fresh project](results/commands-final.jsonl) | 1.893 / 0.228 s | 8.299 / 7.426 s |
| Pooled median | 1.895 / 0.225 s | 8.617 / 6.964 s |

The first two records in each file are warmups. The baseline predates this repository. The raw files document the experiment. Use [commands.py](commands.py) to compare two compatible versions of the CLI on the same live phones.

```sh
python3 bench/commands.py "$OTHER_CHECKOUT/pomekit" > "$out/commands.jsonl"
```

### Storage

Docker's user namespace can see pod files that host-side `du` skips. Measure after the phone containers exit. Use the same filesystem, cache contents and Docker storage driver for comparisons.

```sh
cache=$(realpath "${POMEKIT_HOME:-$HOME/.local/share/pomekit}")
docker run --rm --read-only --network none --cap-drop ALL --cap-add DAC_OVERRIDE \
    -v "$cache:/cache:ro" pomekit:dev du -mx --max-depth=1 /cache
docker system df -v
```

The populated cache occupied 44,865 MiB (78,644 MiB apparent) including 15,042 MiB of builds, 13,706 MiB of runtimes, 9302 MiB under the development home, 3353 MiB of translated code, 1978 MiB for the retained Xcode archive and 672 MiB for Metro. Docker reported 2.24 GB for the phone including its 1.07 GB base, plus 1.45 GB for the development image. These are logical sizes. The host's 5.35 GB BuildKit cache serves multiple projects. Worktree dependencies, saved phone images and that shared cache are outside the directory total. This snapshot does not establish a weeks-long upper bound.
