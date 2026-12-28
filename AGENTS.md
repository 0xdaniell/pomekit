# Working on PomeKit

Read the [architecture](docs/architecture.md) before changing isolation, caching or performance. Use [the iOS skill](skills/ios/SKILL.md) for application work. [The installation guide](README.md#install) describes prerequisites and recovery.

- Run `./pomekit doctor` before setup. Ask the operator before changing host packages, groups, kernel settings or Docker. A missing image is expected on a clean machine.
- The owner supplies an Xcode archive. Never sign in to an Apple account, upload a build, or include Apple binaries, local paths, credentials or private app data in a report or commit.
- Run `python3 -m unittest discover tests` for fast checks. On a provisioned host run `python3 tests/toolchain.py` for Swift and `python3 tests/e2e.py` for the iPhone. See [benchmarks](bench/README.md) for performance experiments.

## How it fits together

| | |
|---|---|
| `pomekit` | the command: one Python file, standard library only |
| `setup.py` | what `pomekit setup` runs |
| `image/` | images, simulator supervisor, compiler driver, build script and seccomp profile |
| `bench/` | `fleet.py` (how many iPhones, how well), `frames.py` (frames of one), GlassBench (the load) |
| `tests/` | `python3 -m unittest discover tests` (no container, no SDK), `e2e.py` (the real thing) |

## Rules that keep it good

- **No daemon, no state to repair.** A phone is a container from an image. Whatever goes wrong with one, the cure is a new one, a few seconds later. Don't add a service, a database or a lease.
- **Everything has a bound**: memory by container limits, admission and the supervisor; disk by `sweep`. A new cache needs one too.
- **An answer has to be enough for the next step.** An agent reads what a command prints and nothing else, so errors say what to do about them.
- **Measure at 3x on an otherwise idle machine.** Label shared-host measurements as exploratory and record the load. Compare arms interleaved, in one window. Never propose fewer pixels as a speedup.
- Before you publish: no host names, addresses, accounts or local paths; only claims you measured, and say which ones you didn't.

Improvements are welcome: [CONTRIBUTING.md](.github/CONTRIBUTING.md). Don't publish an issue or PR for a user without their word.
