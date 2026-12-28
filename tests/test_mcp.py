"""MCP binding, inventory and batch checks without a Docker daemon or simulator."""
import json
from unittest import mock

from test_pomekit import ROOT, Temp, m, load

server = load("mcp_server", ROOT / "mcp_server.py")
HANDLE = "a3a5e22da1fb6432"


class Routing(Temp):
    def setUp(self):
        super().setUp()
        self.tools = {
            name: {"inputSchema": {"properties": dict.fromkeys(["phone", *fields])}}
            for name, fields in {"tap": ["target"], "screenshot": ["marks"], "batch": ["steps"],
                                 "sim_record_video": ["action", "secs", "max_secs", "codec"]}.items()
        }

    def test_implicit_name_scopes_preparation_to_the_thread(self):
        with mock.patch.dict(m.os.environ, T3CODE_THREAD_ID="thread A"):
            first = m.mcp_name(None)
            self.assertEqual(m.mcp_name("dark"), "dark")
            self.assertEqual(m.mcp_name(None), first)
        with mock.patch.dict(m.os.environ, T3CODE_THREAD_ID="thread B"):
            self.assertNotEqual(m.mcp_name(None), first)
        with mock.patch.dict(m.os.environ, T3CODE_THREAD_ID=""):
            self.assertIsNone(m.mcp_name(None))

    def test_tools_come_from_the_pinned_launcher(self):
        available = [{"name": name, "inputSchema": {"properties": {"phone": {}, "target": {}}, "required": ["target"]}}
                     for name in ("tap", "runtime_delete", "dev_run", "share_start")]
        available.append({"name": "expect", "inputSchema": {"properties": {}}})
        available.append({"name": "sim_record_video", "inputSchema": {
            "properties": {k: {} for k in ("phone", "path", "secs", "max_secs")}, "required": ["path"]}})
        data = server.line({"result": {"capabilities": {"prompts": {}}}}) + server.line({"result": {"tools": available}})
        with mock.patch.object(server.subprocess, "run", return_value=mock.Mock(stdout=data)) as run:
            info, tools = server.catalog(self.d / "0.22.2", {"method": "initialize", "id": 1})
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][0].name, "x86sim")
        self.assertEqual(run.call_args.kwargs["env"]["X86SIM_VERSION"], "0.22.2")
        self.assertEqual(info["capabilities"], {"tools": {}})
        self.assertEqual(list(tools), ["tap", "sim_record_video"])
        self.assertEqual(tools["tap"]["inputSchema"]["required"], ["target", "phone"])
        video = tools["sim_record_video"]["inputSchema"]
        self.assertNotIn("path", video["properties"])
        self.assertEqual(video["required"], ["phone"])

    def test_only_managed_devices_with_matching_container_id(self):
        full = HANDLE + "1" * 48
        with mock.patch.object(server.subprocess, "run", return_value=mock.Mock(returncode=0)) as run:
            run.return_value.stdout = f"{full} pomekit-test\n"
            self.assertEqual(server.lookup(HANDLE), (full, "test"))
            self.assertIn("label=pomekit=phone", run.call_args.args[0])
            for row in ("", f"{'1'*64} pomekit-test", f"{full} unrelated", f"{full} pomekit-../dir",
                        f"{full} pomekit-a\n{full} pomekit-b"):
                run.return_value.stdout = row
                with self.assertRaisesRegex(ValueError, "unavailable"):
                    server.lookup(HANDLE)

    def test_reject_unsupported_operations_before_delivery(self):
        def target(name, **args):
            return server.target({"name": name, "arguments": args}, self.tools)
        for handle in ("", None, 123, "phone", "../other", "a"*17):
            with self.assertRaisesRegex(ValueError, "prepare"):
                target("tap", phone=handle)
        self.assertEqual(target("tap", phone=HANDLE, target="id:add"), HANDLE)
        for op in ("runtime_delete", "sim_stop", "app_install", "share_link"):
            with self.assertRaises(ValueError):
                target(op, phone=HANDLE)
        with self.assertRaises(ValueError):
            target("screenshot", phone=HANDLE, path="host.png")
        good = {"tool": "tap", "target": "id:add"}
        self.assertEqual(target("batch", phone=HANDLE, steps=[good]), HANDLE)
        for step in (None, {}, {"tool": "batch"}, {"tool": "sim_record_video"}, {"tool": "sim_stop"}, {**good, "phone": HANDLE},
                     {"tool": "screenshot", "path": "host.png"}):
            with self.assertRaises(ValueError):
                target("batch", phone=HANDLE, steps=[good, step])

    def test_video_arguments(self):
        def validate(**args):
            return server.target({"name": "sim_record_video", "arguments": dict(phone=HANDLE, **args)}, self.tools)
        for args in ({}, {"secs": 2.5}, {"action": "start", "max_secs": 300}, {"action": "status"}, {"action": "stop"}):
            self.assertEqual(validate(**args), HANDLE)
        for args in ({"path": "/tmp/test.mp4"}, {"action": "start", "secs": 1}, {"action": "stop", "max_secs": 4},
                     {"action": "unknown"}, {"secs": 0}, {"secs": True}, {"max_secs": 3}, {"secs": 301}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                validate(**args)

    def test_video_paths_are_boot_scoped_and_survive_reconnection(self):
        folder = self.d / "video.1234"
        args, other = {}, {"action": "start"}
        server.video_request(folder, args)
        server.video_request(folder, other)
        self.assertNotEqual(args["path"], other["path"])
        for action in ("status", "stop"):
            request = {"action": action}
            server.video_request(folder, request)
            self.assertNotIn("path", request)

        def response(path, recording=False):
            result = {"structuredContent": dict(phone="phone", path=path, recording=recording)}
            server.video_reply({"result": result}, folder, HANDLE)
            self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
            return result["structuredContent"]
        src = args["path"]
        start = response(src, True)
        self.assertEqual(start["phone"], HANDLE)
        clip = folder / src.split("/")[-1]
        self.assertEqual(start["path"], str(clip))
        for bad in (src, src.replace(".1234/", ".5678/"), "/net/video.1234/../app", "/work/other.mp4"):
            with self.assertRaises(ValueError):
                response(bad)
        clip.symlink_to(__file__)
        with self.assertRaises(ValueError):
            response(src)
        clip.unlink()
        clip.write_bytes(b"video")
        self.assertEqual(response(src)["path"], start["path"])
