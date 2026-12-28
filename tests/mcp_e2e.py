#!/usr/bin/env python3
"""Integration test for the x86Sim stdio transport. Requires the same installation as tests/e2e.py."""
from concurrent.futures import ThreadPoolExecutor
import base64
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time
import unittest

CLI = Path(__file__).resolve().parents[1] / "pomekit"


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.checkout = shutil.copytree(CLI.parent / "tests/Tally", Path(tmp.name) / "Tally")
        self.server = subprocess.Popen([CLI, "mcp"], cwd=tmp.name, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.close_server)
        self.seq = 0

    def close_server(self):
        self.server.stdin.close()
        self.server.wait(10)
        self.server.stdout.close()
        self.assertEqual(self.server.returncode, 0)

    def cli(self, thread, *args):
        return subprocess.check_output([CLI, *args], cwd=self.checkout, text=True, timeout=360,
                                       env={**os.environ, "POMEKIT_PHONE": "", "T3CODE_THREAD_ID": thread})

    def send(self, method, notify=False, **params):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            self.seq += 1
            msg["id"] = self.seq
        print(json.dumps(msg), file=self.server.stdin, flush=True)
        return self.seq

    def responses(self, *keys):
        results = {}
        while results.keys() != set(keys):
            row = json.loads(self.server.stdout.readline())
            if "id" in row:
                self.assertIn(row["id"], keys)
                self.assertNotIn(row["id"], results)
                results[row["id"]] = row["result"]
        return [results[key] for key in keys]

    def call(self, phone, name, **args):
        return self.send("tools/call", name=name, arguments=dict(phone=phone, **args))

    def check_calls(self, *keys):
        for result in self.responses(*keys):
            self.assertFalse(result.get("isError"), str(result)[:400])

    def test_two_threads_share_checkout(self):
        start = time.monotonic()
        init = self.send("initialize", protocolVersion="2025-11-25", capabilities={}, clientInfo={"name": "test", "version": "1"})
        self.responses(init)
        self.send("notifications/initialized", notify=True)
        tools = self.responses(self.send("tools/list"))[0]["tools"]
        self.assertTrue(all("phone" in t["inputSchema"]["required"] for t in tools))
        video = next(t for t in tools if t["name"] == "sim_record_video")
        self.assertNotIn("path", video["inputSchema"]["properties"])
        print(f"Discovered {len(tools)} tools in {time.monotonic() - start:.3f}s", flush=True)
        self.assertFalse(any(r["checkout"] == str(self.checkout) for r in json.loads(self.cli("a", "ls", "--json"))["phones"]))

        def prepare(thread):
            target = json.loads(self.cli(thread, "prepare"))
            self.addCleanup(self.cli, thread, "-p", target["name"], "down")
            return target

        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(prepare, ("a", "b"))
        a, b = first["phone"], second["phone"]
        self.assertNotEqual(a, b)
        self.assertNotEqual(first["name"], second["name"])
        self.assertEqual(first["bundle_id"], "com.example.tally")
        self.check_calls(*(self.call(s["phone"], "app_launch", bundle_id=s["bundle_id"]) for s in (first, second)))

        def count(device, n):
            return self.call(device, "expect", target="id:count", label=f"Count {n}", timeout=8)

        self.check_calls(count(a, 0), count(b, 0))
        def recording(device, **args):
            result = self.responses(self.call(device, "sim_record_video", **args))[0]
            self.assertFalse(result.get("isError"), result)
            self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
            self.assertEqual(result["structuredContent"]["phone"], device)
            return result["structuredContent"]

        start = recording(a, action="start", max_secs=30)
        self.assertTrue(start["recording"])
        self.assertFalse(recording(b, action="status")["recording"])
        self.check_calls(self.call(a, "batch", steps=[{"tool": "tap", "target": "id:add"},
                         {"tool": "wait_for", "target": "id:count", "label": "Count 1", "timeout": 6}]))
        self.check_calls(count(a, 1), count(b, 0))
        timed = recording(b, secs=1)
        self.assertEqual(recording(a, action="status")["path"], start["path"])
        stopped = recording(a, action="stop")
        self.assertEqual(stopped["path"], start["path"])
        self.assertNotEqual(stopped["path"], timed["path"])
        for clip in (timed, stopped):
            path = Path(clip["path"])
            self.addCleanup(path.unlink, missing_ok=True)
            self.assertTrue(path.is_absolute())
            self.assertFalse(clip["recording"])
            self.assertGreater(clip["frames"], 0)
            self.assertEqual(path.stat().st_size, clip["bytes"])
            with path.open("rb") as f:
                self.assertEqual(f.read(8)[4:], b"ftyp")
        print("Concurrent timed and start/stop recordings returned distinct host MP4s", flush=True)
        result = self.responses(self.call(a, "screenshot", format="png", scale=1))[0]
        frame = next(c for c in result["content"] if c["type"] == "image")
        png = base64.b64decode(frame["data"], validate=True)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack_from(">II", png, 16), (1206, 2622))
        invalid = self.call(a, "batch", steps=[{"tool": "tap", "target": "id:add"},
                           {"tool": "tap", "target": "id:add", "phone": b}])
        self.assertTrue(self.responses(invalid)[0]["isError"])
        self.check_calls(count(a, 1), count(b, 0))
        print("Independent counters after a batch on the first phone", flush=True)
        self.cli("b", "-p", second["name"], "down")
        self.assertTrue(Path(timed["path"]).is_file())
        replacement = json.loads(self.cli("b", "up", "--mcp"))
        self.assertEqual(replacement["name"], second["name"])
        self.assertNotEqual(replacement["phone"], b)
        self.assertTrue(self.responses(self.call(b, "app_list"))[0]["isError"])
        self.check_calls(count(a, 1), self.call(replacement["phone"], "app_list"))
        print("Stale ID refused after replacement. Original phone still active.", flush=True)


if __name__ == "__main__":
    unittest.main()
