"""Route MCP stdio to the selected phone's native x86sim mcp. No listeners or simulator at discovery."""
import asyncio
import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile


# The host owns builds, installs, leases and networking. Only expose tools for a running phone.
TOOLS = frozenset("""
app_launch app_terminate app_list app_state app_logs snapshot tap long_press type fill key press
scroll scroll_to swipe pinch drag set_value wait_for expect screenshot open_url batch
ax_inspect ax_audit ax_action sim_processes sim_push sim_location sim_biometric sim_orientation
""".split())
HINT = "Use the phone ID from pomekit prepare (build and install) or pomekit up --mcp (boot only)."
ENDED = "This iPhone ended or is unavailable. " + HINT


def line(message):
    return (json.dumps(message, separators=(",", ":")) + "\n").encode()


def reply(key, **fields):
    sys.stdout.buffer.write(line(dict(jsonrpc="2.0", id=key, **fields)))
    sys.stdout.buffer.flush()


def failed(key, text):
    reply(key, result={"isError": True, "content": [{"type": "text", "text": text}]})


def catalog(release, init):
    # Query only the pinned launcher's metadata. This also works outside any app checkout.
    binary = release / "tools/launcher/target/release/x86sim"
    query = line(init) + line({"jsonrpc": "2.0", "method": "notifications/initialized"})
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "HOME": tmp, "X86SIM_VERSION": release.name, "X86SIM_ROOT": tmp,
               "X86SIM_DATA": tmp, "X86SIM_CACHE": tmp}
        data = subprocess.run([binary, "mcp"], cwd=tmp, env=env, timeout=10, check=True,
                              input=query + line({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
                              stdout=subprocess.PIPE).stdout
    info, listing = (json.loads(row)["result"] for row in data.splitlines())
    info.update(capabilities={"tools": {}}, instructions=HINT + " Use bundle_id with app_launch. "
                "Every call targets a single boot. Use the returned name for pomekit -p NAME view or down.")
    tools = {}
    for tool in listing["tools"]:
        name = tool["name"]
        schema = tool["inputSchema"]
        if name not in TOOLS or "phone" not in schema["properties"]:
            continue
        schema["properties"]["phone"] = {"description": HINT, "type": "string", "pattern": "^[a-f0-9]{16}$"}
        schema.setdefault("required", []).append("phone")
        if name == "batch":
            tool["description"] = "Run ordered steps on this phone, e.g. [{\"tool\":\"tap\",\"target\":\"id:add\"}]. No nested batch or phone overrides."
        if name == "screenshot":
            schema["properties"].pop("path", None)
            tool["description"] = "Return the screen inline. Use scale=1 for full device pixels or marks=true to outline controls."
        if name == "app_logs":
            schema["properties"].pop("relaunch", None)
            tool["description"] = "Read existing app logs and crash diagnostics."
        tools[name] = tool
    return info, tools


def target(params, tools):
    """Validate the complete batch before forwarding any step. Host identifiers never enter the phone."""
    name, args = params.get("name"), params.get("arguments", {})
    if not isinstance(args, dict) or not isinstance(args.get("phone"), str) or not re.fullmatch(r"[a-f0-9]{16}", args["phone"]):
        raise ValueError(HINT)
    if not isinstance(name, str) or name not in tools or args.keys() - tools[name]["inputSchema"]["properties"].keys():
        raise ValueError("Unsupported tool or argument. Check tools/list.")
    if name == "batch":
        steps = args.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ValueError("Provide a nonempty list of steps.")
        for step in steps:
            sub = step.get("tool") if isinstance(step, dict) else None
            if not isinstance(sub, str) or sub not in tools or sub == "batch" or "phone" in step or (
                    step.keys() - {"tool"} - tools[sub]["inputSchema"]["properties"].keys()):
                raise ValueError("Use only listed tools in a batch, without nested batches or phone overrides.")
    return args["phone"]


def lookup(handle):
    # Never pass a user-supplied name to docker exec. Resolve only our own live phone containers.
    result = subprocess.run(["docker", "ps", "--no-trunc", "--filter", "label=pomekit=phone", "--filter",
                             f"id={handle}", "--format", "{{.ID}} {{.Names}}"], capture_output=True, text=True, timeout=8)
    if result.returncode:
        raise ValueError("Docker is unavailable. Run pomekit doctor.")
    match = re.fullmatch(r"([a-f0-9]{64}) pomekit-([a-z0-9][a-z0-9-]{0,40})", result.stdout.strip())
    if not match or not match[1].startswith(handle):
        raise ValueError(ENDED)
    return match.groups()


class Connection:
    """Keep x86Sim's own reference cache, progress and cancellation across tool calls."""
    def __init__(self, proc, heartbeat):
        self.proc, self.heartbeat = proc, heartbeat
        self.pending = set()
        self.reader = asyncio.create_task(self.receive())

    @classmethod
    async def open(cls, handle, net, init):
        identity, name = await asyncio.to_thread(lookup, handle)
        proc = await asyncio.create_subprocess_exec("docker", "exec", "-i", identity, "x86sim", "mcp",
                                                   stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                   limit=32 << 20)
        try:
            proc.stdin.write(line(init))
            response = await asyncio.wait_for(proc.stdout.readline(), 12)
            if not response or "result" not in json.loads(response):
                raise ValueError(ENDED)
            proc.stdin.write(line({"jsonrpc": "2.0", "method": "notifications/initialized"}))
            return cls(proc, net / name / "use")
        except BaseException:
            proc.stdin.close()
            if proc.returncode is None:
                proc.kill()
            await proc.wait()
            raise

    async def send(self, message):
        os.utime(self.heartbeat)
        key = message["id"]
        self.pending.add(key)
        try:
            self.proc.stdin.write(line(message))
            await self.proc.stdin.drain()
        except (ConnectionError, RuntimeError):
            # The reader may have already reported an interrupted call on EOF.
            if key in self.pending:
                self.pending.remove(key)
                failed(key, ENDED)

    async def receive(self):
        try:
            async for data in self.proc.stdout:
                self.pending.discard(json.loads(data).get("id"))
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
        finally:
            for key in self.pending:
                failed(key, ENDED)
            self.pending.clear()
            self.proc.stdin.close()
            await self.proc.wait()

    async def close(self):
        self.proc.stdin.close()
        try:
            await asyncio.wait_for(asyncio.shield(self.reader), 3)
        except TimeoutError:
            if self.proc.returncode is None:
                self.proc.kill()
            await self.reader


async def route(release, net):
    clients, init, tools = {}, None, {}
    try:
        while raw := await asyncio.to_thread(sys.stdin.buffer.readline):
            try:
                message = json.loads(raw)
            except ValueError:
                reply(None, error={"code": -32700, "message": "Invalid JSON"})
                continue
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                reply(None, error={"code": -32600, "message": "Invalid request"})
                continue
            key, method, params = message.get("id"), message.get("method"), message.get("params", {})
            if key is not None and type(key) not in (str, int):
                reply(None, error={"code": -32600, "message": "Invalid request ID"})
                continue
            if key is None:
                if method == "notifications/cancelled" and isinstance(params, dict):
                    for client in clients.values():
                        if type(params.get("requestId")) in (int, str) and params["requestId"] in client.pending:
                            with contextlib.suppress(ConnectionError, RuntimeError):
                                client.proc.stdin.write(raw)
                continue
            try:
                if method == "initialize":
                    info, tools = catalog(release, message)
                    init = message
                    reply(key, result=info)
                elif method == "ping":
                    reply(key, result={})
                elif not init:
                    reply(key, error={"code": -32600, "message": "Send initialize first."})
                elif method == "tools/list":
                    reply(key, result={"tools": list(tools.values())})
                elif method == "tools/call":
                    if not isinstance(params, dict):
                        raise ValueError(HINT)
                    handle = target(params, tools)
                    clients = {h: c for h, c in clients.items() if not c.reader.done()}
                    if handle not in clients:
                        clients[handle] = await Connection.open(handle, net, init)
                    params["arguments"]["phone"] = "phone"
                    await clients[handle].send(message)
                else:
                    reply(key, error={"code": -32601, "message": "Unknown method"})
            except BrokenPipeError:
                raise
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
                if method == "tools/call":
                    failed(key, str(exc) if isinstance(exc, ValueError) else ENDED)
                else:
                    reply(key, error={"code": -32603, "message": "Cannot load x86Sim MCP. Check pomekit doctor and setup."})
    finally:
        await asyncio.gather(*(client.close() for client in clients.values()))


def serve(release, net):
    try:
        asyncio.run(route(release, net))
    except BrokenPipeError:
        # A client can disconnect immediately after discovery.
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
