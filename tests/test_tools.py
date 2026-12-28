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

    def test_full_resolution_image_alongside_parseable_snapshot(self):
        phone = mock.Mock()
        phone.name, phone.dir = "a", self.d
        def send(*args):
            if args[0] == "screenshot":
                (self.d / Path(args[1]).name).write_bytes(b"image")
            return subprocess.CompletedProcess([], 0, '{"front":"App"}')
        phone.x.side_effect = send
        image = self.d / "output.png"
        with mock.patch("builtins.print") as display:
            m.cmd_see(phone, ["--shot", str(image), "--json"])
        display.assert_called_once_with('{"front":"App"}', end="")
        self.assertCountEqual([call.args for call in phone.x.call_args_list],
                              [("snapshot", "--json"), ("screenshot", mock.ANY)])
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

    def test_service_profiles_are_explicit(self):
        self.assertIsNone(m.service_mode([]))
        self.assertEqual(m.service_mode(["--full"]), "full")
        self.assertEqual(m.service_mode(["--slim"]), "slim")
        with self.assertRaises(m.Fail):
            m.service_mode(["--slim", "--full"])
        with mock.patch.object(m, "HOME", self.d), mock.patch.object(m, "NET", self.d), mock.patch.object(m, "running", return_value={"demo"}):
            phone = m.Phone("demo")
            phone.dir.mkdir()
            phone.note("services", "slim")
            with self.assertRaisesRegex(m.Fail, "different services"):
                phone.start("full")

    def test_debug_targets_the_last_app_or_explicit_bundle(self):
        phone = mock.Mock()
        phone.x.return_value.returncode = 0
        phone.note.return_value = "example.hello"
        with mock.patch.object(m, "toolchain"):
            for args, expected in [(["--batch"], ("example.hello", "--batch")),
                                   (["example.other", "--batch"], ("example.other", "--batch")),
                                   (["--stop"], ("--stop",))]:
                self.assertEqual(m.cmd_debug(phone, args), 0)
                opts = () if "--stop" in args else ("--", "-O", "settings set target.memory-module-load-level minimal",
                                                    "-O", "settings set target.preload-symbols false")
                self.assertEqual(phone.x.call_args.args, ("debug", *expected, *opts))
            m.cmd_debug(phone, ["--", "-O", "settings set target.preload-symbols true"])
            self.assertEqual(phone.x.call_args.args.count("--"), 1)
            self.assertEqual(phone.x.call_args.args[-1], "settings set target.preload-symbols true")
            phone.note.return_value = ""
            with self.assertRaisesRegex(m.Fail, "bundle identifier"):
                m.cmd_debug(phone, [])

    def test_translation_requires_complete_image(self):
        with mock.patch.object(sys, "argv", ["setup.py", str(self.d)]):
            setup = load("setup_translation", ROOT / "setup.py")
        aot = self.d / "aot"
        (aot / "aot").mkdir(parents=True)
        progress = aot / "aot/progress.json"
        image = aot / "test.aot"
        self.assertFalse(setup.translated())
        progress.write_text('{"state":"done","failed":[]}')
        image.touch()
        self.assertFalse(setup.translated())
        image.write_bytes(b"ready")
        self.assertTrue(setup.translated())
        for bad in ('{', '[]', '{"state":"working"}', '{"state":"done","failed":[1]}'):
            progress.write_text(bad)
            self.assertFalse(setup.translated())

    def test_ipa_inspection_only_reads_top_level_app(self):
        import plistlib
        import struct
        import zipfile
        macho = load("archive", ROOT / "image/macho.py")
        path = self.d / "example.ipa"
        info = plistlib.dumps(dict(CFBundleIdentifier="example.test", CFBundleExecutable="Demo"))
        program = struct.pack("<14I", 0xFEEDFACF, 0x0100000C, 0, 2, 1, 24, 0, 0, 0x32, 24, 2, 27 << 16, 27 << 16, 0)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("Payload/Demo.app/Info.plist", info)
            z.writestr("Payload/Demo.app/Demo", program)
            z.writestr("Payload/Demo.app/embedded.mobileprovision", b"placeholder")
            z.writestr("Payload/Demo.app/Watch/Other.app/Info.plist", b"not the app")
        before = path.read_bytes()
        result = macho.inspect_ipa(path)
        self.assertEqual(result["bundle"], "example.test")
        self.assertEqual(result["platform"], "ios")
        self.assertTrue(result["profile_present"])
        self.assertFalse(result["code_signature_command"])
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.d / "Payload").exists())
        with zipfile.ZipFile(path, "a") as z:
            z.writestr("Payload/Second.app/Info.plist", info)
        with self.assertRaisesRegex(ValueError, "one top-level"):
            macho.inspect_ipa(path)

    def test_wait_out_transient_pressure_but_bound_sustained_stalls(self):
        with mock.patch.object(m.time, "sleep") as pause, mock.patch.object(m, "stalled", side_effect=[7, 6, 2]):
            m.wait_for_pressure()
            self.assertEqual(pause.call_count, 2)
        with mock.patch.object(m.time, "sleep") as pause, mock.patch.object(m, "stalled", return_value=10), \
                mock.patch.object(m.time, "monotonic", side_effect=[100, 100, 130]):
            m.wait_for_pressure()
            pause.assert_called_once_with(1)
        with mock.patch.object(m.time, "sleep") as pause, mock.patch.object(m, "stalled", return_value=0):
            m.wait_for_pressure()
            pause.assert_not_called()

    def test_catalogs_stage_outside_the_checkout_only(self):
        app = self.d / "App"
        catalog = app / "Assets.xcassets"
        catalog.mkdir(parents=True)
        (catalog / "Contents.json").write_text("{}")
        (app / "External.xcassets").symlink_to(catalog)
        (app / "App.xcodeproj").mkdir()
        upper = self.d / "upper"
        build = m.Build(m.Checkout(app))
        with mock.patch.object(m.os, "listxattr", return_value=[]):
            build.stage_catalogs(upper)
            self.assertFalse(upper.exists())
        with mock.patch.object(m.os, "listxattr", return_value=["system.posix_acl_access"]):
            build.stage_catalogs(upper)
        copy = upper / catalog.relative_to(build.c.root) / "Contents.json"
        self.assertEqual(copy.read_text(), "{}")
        self.assertFalse((copy.parent.parent / "External.xcassets").exists())
        copy.write_text("changed")
        self.assertEqual((catalog / "Contents.json").read_text(), "{}")

    def test_retry_only_an_early_launcher_failure_and_only_once(self):
        phone = m.Phone("tests")
        for cause in ("Timed out waiting for shellspawn in container",
                      "simhost: launchd_sim killed by signal 11 (logs: launcher)"):
            error = m.LauncherFailure(f"the iPhone did not start: it did not boot: {cause}")
            with self.subTest(cause=cause), mock.patch.object(m, "HOME", self.d), \
                    mock.patch.object(phone, "_boot") as boot, mock.patch.object(phone, "stop") as stop:
                boot.side_effect = [error, None]
                phone.start("full", "pomekit:phone", "/project")
                self.assertEqual(boot.call_args_list, [mock.call("full", "pomekit:phone", "/project")] * 2)
                stop.assert_called_once()
                boot.reset_mock()
                boot.side_effect = error
                with self.assertRaises(m.Fail):
                    phone.start()
                self.assertEqual(boot.call_count, 2)
                stop.reset_mock()
                for failure in (m.LauncherFailure("the iPhone did not start: out of memory"),
                                m.LauncherFailure("simhost: launchd_sim killed by signal 110"),
                                m.Fail("no room for another iPhone")):
                    boot.side_effect = failure
                    with mock.patch.object(phone, "note", return_value=cause), self.assertRaises(m.Fail):
                        phone.start()
                stop.assert_not_called()

    def test_full_service_phones_reserve_more_memory_until_ready(self):
        with mock.patch.object(m, "NET", self.d):
            for name, services in (("one", "full"), ("two", "slim"), ("three", "std")):
                (self.d / name).mkdir()
                m.Phone(name).note("services", services)
            names = ["one", "two", "three"]
            self.assertEqual(m.boot_reservation(names), 5120 + 2000 * 2)
            (self.d / "one/ready").touch()
            self.assertEqual(m.boot_reservation(names), 4000)
            self.assertEqual(m.boot_reservation([]), 0)

    def test_return_to_home_screen_is_a_failed_launch(self):
        phone = mock.Mock()
        phone.x.return_value.stdout = "device phone · front com.apple.springboard\nhome screen:\n"
        with mock.patch.object(m.time, "time", side_effect=[0, 60]):
            with self.assertRaisesRegex(m.Fail, "com.apple.springboard"):
                m.show(phone, "example.app", False)
