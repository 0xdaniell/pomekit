# Driving the phones over MCP

PomeKit serves [x86Sim](https://github.com/x86sim/x86sim)'s MCP tools for the phones it started. Discovering the tools starts no phone.

## Connect a client

Register a local stdio server named `x86sim`. Its command is the absolute path printed by `command -v pomekit`, and its only argument is `mcp`. In T3 Code use the environment's MCP server settings and leave eager startup off. The [iOS skill](../skills/ios/SKILL.md) covers device selection and interaction. Ask the agent explicitly to use x86Sim through MCP when its host defaults to the Device panel, which is independent of these phones.

## Prepare a phone and use it

1. Run `pomekit prepare` in the app's folder. It takes the same flags as `run` and stops after installing. For a phone without an app, run `pomekit up --mcp`.
2. Both print JSON. Pass its `phone` and `bundle_id` to `app_launch`, then the same `phone` to `snapshot`, `tap`, `expect` or `screenshot`. The ID expires with that boot.
3. Use the separate `name` on the command line: `pomekit -p NAME view` opens a local browser viewer and `pomekit -p NAME down` discards the phone.

With `T3CODE_THREAD_ID` set, both commands default to a separate phone for each thread and checkout. An explicit `-p NAME` or `POMEKIT_PHONE` takes precedence. Other clients that share a checkout should choose distinct names.

See [how calls are routed](architecture.md#routing-mcp-calls) and [the two-phone test](../tests/mcp_e2e.py).

## Record the screen

Call `sim_record_video` with the same `phone` as your other actions. For a five-second clip pass `secs=5`. To record an interaction, call it with `action=start` and an optional `max_secs` (300 by default), perform the actions, then call it with `action=stop`. `action=status` reports progress. Send these as separate calls outside `batch`.

The result gives an absolute path on the host. Copy the finished MP4 within 24 hours if you want to keep it. The recording is H.264 at the phone's native resolution with the screen's actual timestamps, so a static screen produces few frames. To measure fresh updates during scrolling, see [checking motion](../bench/README.md#recorded-motion).
