# Commands and settings

Run the commands inside the app's folder or any folder below it. `pomekit --help` prints the full list, and `pomekit x --help` lists x86Sim's own actions on the phone.

## Everyday commands

| Goal | Command |
|---|---|
| Build, start a phone and open the app | `pomekit run`, or `pomekit run path/to/app` |
| Use another phone in the same checkout | `pomekit -p second run` |
| Rebuild the native app from scratch | `pomekit run --force` |
| Embed the JavaScript in a Simulator build, without Metro | `pomekit run --release` |
| Start with the full list of system services | `pomekit -p services run --full` |
| Build and install without opening, for an MCP client | `pomekit prepare` |
| Read the screen as text, with a full-resolution picture | `pomekit see --shot screen.png` |
| Watch or control a phone in a local browser | `pomekit view` |
| Record a five-second clip | `pomekit record flow.mp4 5` |
| Reach a development server on this machine from the phone | `pomekit port 3000` |
| Run the project's iOS tests | `pomekit test` |
| Inspect live threads and resume the app | `pomekit debug --batch -o 'thread list' -o 'process detach'` |
| Measure a phone's resources for ten seconds | `pomekit profile 10` |
| Read logs of the app, Metro or the build | `pomekit logs`, `pomekit logs metro`, `pomekit logs build` |
| List the phones and the room left for more | `pomekit ls`, `pomekit ls --json` |
| Read Mach-O load commands | `pomekit tool llvm-objdump --macho --private-headers Sample` |
| List the available SDKs | `pomekit platforms` |
| Discard this checkout's phone and its data | `pomekit down` |
| Remove reusable build outputs | `pomekit gc --all` |

Swift on Linux, other Apple targets, debugging and signing are in [workflows](workflows.md).

## Settings

`pomekit config` prints the values in effect. They come from `~/.config/pomekit/config.toml`, which is optional, and environment variables override it. `POMEKIT_CONFIG` selects a different file. If the default data folder, `~/.local/share/pomekit`, is on a disk that is too small, set another absolute path before installing.

```toml
home = "/data/pomekit"
builds = 2
jobs = 8
idle = 1800
network = "bridge"
```

| Setting | Variable | Purpose |
|---|---|---|
| `home` | `POMEKIT_HOME` | Data folder, an absolute path |
| `builds` | `POMEKIT_BUILDS` | Builds that run at the same time, 2 by default. Use one value across agents. |
| `jobs` | `POMEKIT_JOBS` | Jobs per native build, by default two fewer than the CPU's threads. Use one value across agents. |
| `idle` | `POMEKIT_IDLE` | Seconds without a command before a phone exits, 1800 by default |
| `network` | `POMEKIT_NETWORK` | The phone's network, `bridge` or `none` |
| | `POMEKIT_PHONE` | The phone for one shell, the same as `-p NAME` |
| | `POMEKIT_DOWNLOADS` | A separate disk for the iOS download during setup |
| | `POMEKIT_BIN` | Folder for the installer's command link, `~/.local/bin` by default |
