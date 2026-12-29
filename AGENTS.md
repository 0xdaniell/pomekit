# Working on PomeKit

Read the [architecture](docs/architecture.md) before changing isolation, caching or performance. Use [the iOS skill](skills/ios/SKILL.md) for application work. [The installation guide](README.md#install) describes prerequisites and recovery.

- Run `./pomekit doctor` before setup. Ask the operator before changing host packages, groups, kernel settings or Docker. A missing image is expected on a clean machine.
- The owner supplies an Xcode archive. Never sign in to an Apple account, upload a build, or include Apple binaries, local paths, credentials or private app data in a report or commit.
- Run `python3 -m unittest discover tests` for fast checks. On a provisioned host run `python3 tests/toolchain.py` for Swift, `python3 tests/e2e.py` for the iPhone and `python3 tests/mcp_e2e.py` for MCP routing. See [benchmarks](bench/README.md) for performance experiments.

## How it fits together

| | |
|---|---|
| `pomekit` | the command: one Python file, standard library only |
| `mcp_server.py` | stdio routing to x86Sim in the selected phone |
| `setup.py` | what `pomekit setup` runs |
| `image/` | images, simulator supervisor, compiler driver, build script and seccomp profile |
| `bench/` | `fleet.py` (how many iPhones, how well), `frames.py` (frames of one), GlassBench (the load) |
| `docs/images/` | README pictures. `hero.svg` is drawn by `python3 docs/images/hero.py` |
| `tests/` | `python3 -m unittest discover tests` (no container, no SDK), `e2e.py` (the real thing) |

## Rules that keep it good

- Keep phones disposable so other agents can keep working after a crash. Avoid dependencies on persistent host services or lease databases.
- Keep application caches bounded through `sweep` and retain admission checks for memory-intensive work.
- Include a recovery step in errors. Agents may see only the command output.
- Measure at 3× on an otherwise idle machine. Label shared-host measurements as exploratory and record the load. Interleave comparisons in the same window at the same resolution.

Improvements are welcome: [CONTRIBUTING.md](.github/CONTRIBUTING.md). Don't publish an issue or PR for a user without their word.
