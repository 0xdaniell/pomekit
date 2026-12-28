from pathlib import Path
import subprocess
import sys
from unittest import mock

from test_pomekit import ROOT, Temp, load, m


class Tools(Temp):
    def test_settings_precedence(self):
        cfg = self.d / "config.toml"
        cfg.write_text('idle=120\nbuilds=3\njobs=5\nnetwork="none"\n')
        value = m.settings(cfg, {"POMEKIT_IDLE": "61", "POMEKIT_HOME": str(self.d)})
        self.assertEqual(value, dict(idle=61, builds=3, jobs=5, network="none", home=str(self.d)))

    def test_invalid_config(self):
        cfg = self.d / "config.toml"
        for bad in ("builds=0", "builds=true", "jobs=-2", "idle=0", "job=2", 'network="host"', 'home="relative"'):
            cfg.write_text(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.settings(cfg, {})

    def test_targets_and_argument_boundaries(self):
        with mock.patch.object(m, "toolchain"), mock.patch.object(m, "HOME", self.d), mock.patch.object(m, "dev") as run:
            run.return_value = subprocess.CompletedProcess([], 7)
            for name, (sdk, triple) in m.PLATFORMS.items():
                m.sdk_for(sdk).mkdir(parents=True)
                self.assertEqual(m.compiler("swiftc", ["--platform", name, "-o", "a b"]), 7)
                self.assertEqual(run.call_args.args[-4:], ("arm64-apple-" + triple, "swiftc", "-o", "a b"))
                self.assertIn(sdk + ".sdk", run.call_args.args[2])
            self.assertEqual(m.compiler("swift", ["test", "--filter", "Unit"]), 7)
            self.assertEqual(run.call_args.args[1:], ("swift", "test", "--filter", "Unit"))

    def test_unknown_tool_or_missing_sdk(self):
        with mock.patch.object(m, "toolchain"), mock.patch.object(m, "HOME", self.d), mock.patch.object(m, "dev") as run:
            for args in (["--platform", "ios"], ["--platform", "bad"], ["--platform"]):
                with self.assertRaises(m.Fail):
                    m.compiler("swiftc", args)
            with self.assertRaises(m.Fail):
                m.compiler("tool", ["sh"])
            run.assert_not_called()

    def test_retry_only_transient_download_errors(self):
        with mock.patch.object(sys, "argv", ["setup.py", str(self.d)]):
            setup = load("setup_retry", ROOT / "setup.py")
        lost = setup.m.Fail("curl: (56) connection closed")
        with mock.patch.object(setup.time, "sleep"), mock.patch.object(setup, "x", side_effect=[lost, "ok"]) as x:
            self.assertEqual(setup.fetch_runtime(), "ok")
            self.assertEqual(x.call_count, 2)
        for failure, calls in ((setup.m.Fail("disk full"), 1), (lost, 3)):
            with mock.patch.object(setup.time, "sleep"), mock.patch.object(setup, "x", side_effect=failure) as x:
                with self.assertRaises(setup.m.Fail):
                    setup.fetch_runtime()
                self.assertEqual(x.call_count, calls)

    def test_port_values(self):
        for port in ("65536", "0", "../1", "-1", "notanumber"):
            with self.assertRaises(m.Fail):
                m.cmd_port(None, [port])

    def test_single_request_for_accessibility_and_image(self):
        phone = mock.Mock()
        phone.name, phone.dir = "a", self.d
        def send(*args):
            (self.d / Path(args[2]).name).write_bytes(b"image")
            return subprocess.CompletedProcess([], 0, "front App")
        phone.x.side_effect = send
        image = self.d / "output.png"
        with mock.patch("builtins.print") as display:
            m.cmd_see(phone, ["--shot", str(image), "--json"])
        display.assert_any_call("front App", end="")
        self.assertEqual(phone.x.call_count, 1)
        self.assertEqual(phone.x.call_args.args[0:2], ("snapshot", "--screenshot"))
        self.assertEqual(image.read_bytes(), b"image")

    def test_device_metadata_is_read_only(self):
        import struct
        macho = load("macho", ROOT / "image/macho.py")
        data = bytearray(struct.pack("<14I", 0xFEEDFACF, 0x0100000C, 0, 2, 1, 24, 0, 0, 0x32, 24, 2, 27 << 16, 27 << 16 | 3 << 8, 0))
        self.assertEqual(macho.describe(data)["platform"], "ios")
        self.assertEqual(macho.describe(data)["sdk"], "27.3")
        with self.assertRaises(ValueError):
            macho.stamp(data, "26.0")
        for length in (0, 31, 40, 55):
            with self.assertRaises(ValueError):
                macho.describe(data[:length])
