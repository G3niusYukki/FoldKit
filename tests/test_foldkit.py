from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fontTools.ttLib import TTFont

from foldkit import __version__, server
from foldkit.actions import APPS, Toolbox
from foldkit.adb import AdbClient, AdbError, DeviceManager, _parse_kv, _parse_packages
from foldkit.catalog import FONTS, font_path, public_fonts, sha256_file
from foldkit.config import APK_DIR, FONT_DIR, LICENSE_DIR, WEB_DIR
from foldkit.jobs import JobManager
from foldkit.weights import WeightMetadataError, opendiy_local_id, patch_metadata, weight_declaration


class CatalogAndFilesTests(unittest.TestCase):
    def test_six_unique_fonts_with_valid_integrity_check_sums(self) -> None:
        self.assertEqual(len(FONTS), 6)
        self.assertEqual(len({font["id"] for font in FONTS}), 6)
        for font in FONTS:
            path = font_path(font["id"])
            if font["id"] == "pingfang" and not path.is_file():
                # PingFang is optional and intentionally never redistributed.
                self.assertTrue((WEB_DIR / "previews" / font["preview"]).is_file(), font["preview"])
                self.assertTrue((LICENSE_DIR / font["license_file"]).is_file(), font["license_file"])
                continue
            self.assertTrue(path.is_file(), f"missing {path}")
            self.assertEqual(sha256_file(path), font["sha256"], font["id"])
            self.assertTrue((WEB_DIR / "previews" / font["preview"]).is_file(), font["preview"])
            license_path = LICENSE_DIR / font["license_file"]
            self.assertTrue(license_path.is_file(), str(license_path))
            self.assertGreater(license_path.stat().st_size, 50, str(license_path))

    def test_public_fonts_are_safe_for_ui(self) -> None:
        items = public_fonts()
        self.assertEqual(len(items), 6)
        for item in items:
            self.assertNotIn("sha256", item)
            self.assertEqual(item["ready"], font_path(item["id"]).is_file())
            if item["id"] != "pingfang":
                self.assertTrue(item["ready"], f"{item['id']} is missing; run ./setup.sh first")
            if item["ready"]:
                self.assertGreater(item["file_size"], 0)
            self.assertTrue(item["download_url"].startswith("/api/fonts/"))

    def test_pinned_apks_exist_and_match_hashes(self) -> None:
        self.assertEqual(set(APPS), {"shizuku", "opendiy"})
        for app in APPS.values():
            path = APK_DIR / app["file"]
            self.assertTrue(path.is_file(), str(path))
            self.assertEqual(sha256_file(path), app["sha256"], app["name"])

    @unittest.skipUnless(font_path("pingfang").is_file(), "optional PingFang font is not supplied")
    def test_pingfang_really_has_wght_and_wdth_axes(self) -> None:
        font = TTFont(font_path("pingfang"), lazy=True)
        try:
            axes = {
                axis.axisTag: (axis.minValue, axis.defaultValue, axis.maxValue)
                for axis in font["fvar"].axes
            }
        finally:
            font.close()
        self.assertEqual(axes["wght"], (100, 500, 900))
        self.assertEqual(axes["wdth"], (80, 100, 120))
        font_entry = next(item for item in FONTS if item["id"] == "pingfang")
        self.assertEqual(font_entry["weight_values"], list(range(100, 1000, 100)))
        self.assertEqual(opendiy_local_id(font_path("pingfang")), "7a37a876-29c3-5695-61b7-0fc337560aa7")

    def test_variable_weight_lists_match_each_font_files_named_instances(self) -> None:
        for entry in FONTS:
            if not entry.get("weight_values"):
                continue
            path = font_path(entry["id"])
            if not path.is_file():
                continue
            font = TTFont(path, lazy=True)
            try:
                actual = sorted({int(instance.coordinates["wght"]) for instance in font["fvar"].instances})
            finally:
                font.close()
            self.assertEqual(entry["weight_values"], actual, entry["id"])

    def test_declarative_license_and_web_assets_present(self) -> None:
        for name in ("index.html", "style.css", "app.js", "favicon.svg"):
            self.assertTrue((WEB_DIR / name).is_file(), name)
        root = Path(__file__).resolve().parent.parent
        self.assertTrue((root / "native" / "main.swift").is_file())
        self.assertTrue((root / "native" / "Info.plist").is_file())
        self.assertIn("SIL OPEN FONT LICENSE", (LICENSE_DIR / "OFL-LXGW-WenKai.txt").read_text(encoding="utf-8"))


class AdbParsingTests(unittest.TestCase):
    def test_kv_payload(self) -> None:
        parsed = _parse_kv("FK0=2608BPX34C\nFK1=lhasa\nnoise\nFK4=17\n", "FK")
        self.assertEqual(parsed["ro.product.model"], "2608BPX34C")
        self.assertEqual(parsed["ro.product.device"], "lhasa")
        self.assertEqual(parsed["ro.build.version.sdk"], "17")

    def test_packages_payload(self) -> None:
        raw = (
            "@@PKG:moe.shizuku.privileged.api\n"
            "    versionName=14.0.48-next\n"
            "    codePath=/data/app/~~abc/moe.shizuku.privileged.api-xyz/base.apk\n"
            "@@PKG:com.opendiyfont.app\n"
            "@@PKG:mtz.hyper.themetool\n"
            "    versionName=3.0.0\n"
        )
        parsed = _parse_packages(raw)
        shizuku = parsed["moe.shizuku.privileged.api"]
        self.assertTrue(shizuku["installed"])
        self.assertEqual(shizuku["version"], "14.0.48-next")
        self.assertTrue(shizuku["code_path"].endswith("base.apk"))
        self.assertFalse(parsed["com.opendiyfont.app"]["installed"])
        self.assertEqual(parsed["mtz.hyper.themetool"]["version"], "3.0.0")

    def test_mdns_parser_and_missing_connection(self) -> None:
        client = AdbClient("/bin/true")
        output = (
            "List of discovered mdns services\n"
            "adb-EXAMPLE0000-vvgmUQ._adb-tls-connect._tcp Android_DEMO.local:41557\n"
            "adb-EXAMPLE0000-abc._adb-tls-pairing._tcp Android_DEMO.local:37471\n"
        )
        with patch.object(client, "run", return_value=SimpleNamespace(returncode=0, stdout=output, stderr="")):
            services = client.mdns_services()
        self.assertEqual(len(services), 2)
        self.assertEqual(services[0]["kind"], "connect")
        self.assertEqual(services[0]["address"], "Android_DEMO.local:41557")
        self.assertEqual(services[1]["kind"], "pairing")

    def test_screen_png_discards_android17_warning_bytes(self) -> None:
        png = b"\x89PNG\r\n\x1a\n" + b"fake-png-body"
        warning = b"[Warning] Multiple displays were detected. The screenshot is from display 0.\n"
        client = AdbClient("/bin/true")
        with patch.object(
            client,
            "run",
            return_value=SimpleNamespace(returncode=0, stdout=warning + png, stderr=b""),
        ):
            self.assertEqual(client.screen_png("serial"), png)
        with patch.object(
            client,
            "run",
            return_value=SimpleNamespace(returncode=0, stdout=b"not-an-image", stderr=b""),
        ):
            with self.assertRaises(AdbError):
                client.screen_png("serial")

    def test_workspace_full_screen_device_can_be_selected(self) -> None:
        class FakeAdb:
            def devices(self) -> list[dict[str, str]]:
                return [
                    {"serial": "Android_X.local:41557", "state": "device"},
                    {"serial": "USB123", "state": "offline"},
                ]

        with tempfile.TemporaryDirectory() as tmp:
            manager = DeviceManager(FakeAdb(), state_file=Path(tmp) / "selected.json")
            self.assertEqual(manager.active_serial(), "Android_X.local:41557")
            self.assertEqual(json.loads((Path(tmp) / "selected.json").read_text())["serial"], "Android_X.local:41557")
            with self.assertRaises(AdbError):
                manager.select("USB123")

    def test_pair_validates_user_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = DeviceManager(AdbClient("/bin/true"), state_file=Path(tmp) / "selected.json")
            for host, port, code in (("bad host", "12345", "123456"), ("127.0.0.1", "99999", "123456"), ("127.0.0.1", "12345", "abc")):
                with self.assertRaises(AdbError):
                    manager.pair_and_connect(host, port, code)


class WeightMetadataTests(unittest.TestCase):
    LOCAL_ID = "7a37a876-29c3-5695-61b7-0fc337560aa7"

    def metadata(self) -> dict:
        return {
            "localId": self.LOCAL_ID,
            "descriptions": {"fallback": "Imported by OpenDIYFont 1.4.10"},
            "fontWeight": None,
            "hash": "fixed-legal-template",
            "contentPath": "fixed-content-path",
        }

    def test_patch_declares_weights_without_touching_any_other_field(self) -> None:
        original = self.metadata()
        payload, changed = patch_metadata(json.dumps(original), self.LOCAL_ID, [500, 100, 900, 500])
        self.assertTrue(changed)
        parsed = json.loads(payload)
        self.assertEqual(parsed["fontWeight"], "100,500,900")
        self.assertEqual(parsed["hash"], original["hash"])
        self.assertEqual(parsed["contentPath"], original["contentPath"])
        self.assertEqual(parsed["descriptions"], original["descriptions"])
        again, changed_again = patch_metadata(payload, self.LOCAL_ID, [100, 500, 900])
        self.assertFalse(changed_again)
        self.assertEqual(json.loads(again), parsed)

    def test_patch_refuses_other_resources_and_malformed_values(self) -> None:
        foreign = self.metadata()
        foreign["descriptions"]["fallback"] = "Some official theme"
        wrong_id = self.metadata()
        wrong_id["localId"] = "00000000-0000-0000-0000-000000000000"
        bad_weight = self.metadata()
        bad_weight["fontWeight"] = ["100", "900"]
        for raw in ("not-json", "[]", json.dumps(foreign), json.dumps(wrong_id), json.dumps(bad_weight)):
            with self.assertRaises(WeightMetadataError):
                patch_metadata(raw, self.LOCAL_ID, [100, 900])
        for weights in ([], [0], [1001]):
            with self.assertRaises(WeightMetadataError):
                weight_declaration(weights)


class FontJobTests(unittest.TestCase):
    def test_send_font_pushes_to_visible_downloads_root_and_opens_app(self) -> None:
        class FakeAdb:
            def __init__(self) -> None:
                self.shells: list[tuple[str, str]] = []
                self.pushes: list[tuple[str, Path, str]] = []
                self.launches: list[tuple[str, str]] = []

            def shell(self, serial: str, script: str, *, timeout: float = 30, check: bool = True) -> str:
                self.shells.append((serial, script))
                return ""

            def push(self, serial: str, local: Path, remote: str, *, timeout: float = 300) -> str:
                self.pushes.append((serial, local, remote))
                return "1 file pushed"

            def launch(self, serial: str, component: str, *, timeout: float = 20) -> str:
                self.launches.append((serial, component))
                return "ok"

        class FakeDevices:
            def require_serial(self) -> str:
                return "TEST:5555"

        class FakeState:
            def __init__(self) -> None:
                self.invalidated = 0

            def snapshot(self, force: bool = False) -> dict:
                return {"opendiy": {"installed": True}, "transport": "无线 ADB"}

            def invalidate(self) -> None:
                self.invalidated += 1

        fake_adb = FakeAdb()
        toolbox = Toolbox(adb=fake_adb, devices=FakeDevices(), jobs=JobManager(max_workers=1))  # type: ignore[arg-type]
        toolbox.state = FakeState()  # type: ignore[assignment]
        try:
            job = toolbox.send_font("lxgw")
            done = toolbox.jobs.wait(job.id, timeout=30)
            self.assertIsNotNone(done)
            assert done is not None
            self.assertEqual(done.status, "success", done.error)
            self.assertEqual(fake_adb.pushes[0][2], "/sdcard/Download/LXGWWenKai.ttf")
            self.assertIn("/sdcard/Download", fake_adb.shells[0][1])
            self.assertEqual(fake_adb.launches[0][1], "com.opendiyfont.app/.MainActivity")
            self.assertTrue(done.result["show_guide"])
        finally:
            toolbox.jobs.shutdown()

    @unittest.skipUnless(font_path("pingfang").is_file(), "optional PingFang font is not supplied")
    def test_declare_weights_patches_both_metadata_files_and_opens_theme_page(self) -> None:
        source = font_path("pingfang")
        local_id = opendiy_local_id(source)
        pushed: dict[str, bytes] = {}

        class FakeAdb:
            def __init__(self) -> None:
                self.theme_command: list[str] = []
                self.shells: list[str] = []

            def shell(self, serial: str, script: str, *, timeout: float = 30, check: bool = True) -> str:
                self.shells.append(script)
                if "wc -c <" in script:
                    return str(source.stat().st_size)
                return ""

            def run(self, args: list[str], *, serial: str | None = None, timeout: float = 30, check: bool = False, binary: bool = False) -> SimpleNamespace:
                if args[0] == "exec-out":
                    kind = "theme" if "/meta/theme/" in args[2] else "fonts"
                    data = {
                        "localId": local_id,
                        "descriptions": {"fallback": "Imported by OpenDIYFont 1.4.10"},
                        "fontWeight": None,
                        "hash": "untouched",
                        "kind": kind,
                    }
                    return SimpleNamespace(returncode=0, stdout=json.dumps(data).encode("utf-8"), stderr=b"")
                if args[0] == "shell":
                    self.theme_command = args
                    return SimpleNamespace(
                        returncode=0,
                        stdout="Status: ok\nActivity: com.android.thememanager/.ThemeDetailActivity\n",
                        stderr="",
                    )
                raise AssertionError(args)

            def push(self, serial: str, local: Path, remote: str, *, timeout: float = 300) -> str:
                pushed[remote] = Path(local).read_bytes()
                return "1 file pushed"

        class FakeDevices:
            def require_serial(self) -> str:
                return "TEST:5555"

        class FakeState:
            def snapshot(self, force: bool = False) -> dict:
                return {"opendiy": {"installed": True}}

        fake_adb = FakeAdb()
        toolbox = Toolbox(adb=fake_adb, devices=FakeDevices(), jobs=JobManager(max_workers=1))  # type: ignore[arg-type]
        toolbox.state = FakeState()  # type: ignore[assignment]
        try:
            job = toolbox.declare_font_weights("pingfang")
            done = toolbox.jobs.wait(job.id, timeout=30)
            self.assertIsNotNone(done)
            assert done is not None
            self.assertEqual(done.status, "success", done.error)
            self.assertTrue(done.result["changed"])
            self.assertEqual(done.result["weights"], list(range(100, 1000, 100)))
            self.assertEqual(
                set(pushed),
                {
                    f"/storage/emulated/0/Android/data/com.android.thememanager/files/MIUI/theme/.data/meta/theme/{local_id}.mrm",
                    f"/storage/emulated/0/Android/data/com.android.thememanager/files/MIUI/theme/.data/meta/fonts/{local_id}.mrm",
                },
            )
            for raw in pushed.values():
                parsed = json.loads(raw)
                self.assertEqual(parsed["fontWeight"], "100,200,300,400,500,600,700,800,900")
                self.assertEqual(parsed["hash"], "untouched")
            self.assertIn("android.intent.action.VIEW", fake_adb.theme_command)
            self.assertTrue(any(arg.startswith("ViewLocalResource://") and arg.endswith(f"#{local_id}") for arg in fake_adb.theme_command))
            self.assertTrue(any("com.android.thememanager" in arg for arg in fake_adb.theme_command))
            self.assertTrue(any("chmod 660" in script for script in fake_adb.shells))
            with self.assertRaises(AdbError):
                toolbox.declare_font_weights("lxgw")
        finally:
            toolbox.jobs.shutdown()


class LocalHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        class FakeJobs:
            def get(self, _job_id: str) -> None:
                return None

        class FakeToolbox:
            jobs = FakeJobs()

            def overview(self) -> dict:
                return {"app": {"name": "FoldKit", "version": "test"}, "device": {"connected": True}}

            def apps(self) -> list[dict]:
                return [{"id": "shizuku", "ready": True}]

            def declare_font_weights(self, font_id: str) -> SimpleNamespace:
                return SimpleNamespace(public=lambda: {"id": "weights-job", "kind": "weights", "font_id": font_id})

        class TestHandler(server.Handler):
            toolbox = FakeToolbox()

        cls.httpd = server.FoldKitHTTPServer(("127.0.0.1", 0), TestHandler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=2)

    def get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as response:
            return response.status, dict(response.headers), response.read()

    def test_ping_spa_and_overview(self) -> None:
        status, headers, body = self.get("/api/ping")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["app"], "FoldKit")
        self.assertEqual(json.loads(body)["version"], __version__)
        self.assertTrue(headers["X-Content-Type-Options"] == "nosniff")

        status, headers, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("FoldKit", body.decode("utf-8"))
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])

        status, _, body = self.get("/api/overview")
        payload = json.loads(body)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["apps"][0]["id"], "shizuku")

    def test_static_assets_and_traversal_are_handled(self) -> None:
        status, _, body = self.get("/assets/previews/pingfang.png")
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith(b"\x89PNG"))
        try:
            self.get("/assets/../../foldkit/config.py")
        except urllib.error.HTTPError as caught:
            self.assertEqual(caught.code, 404)
            caught.close()
        else:
            self.fail("path traversal should not return a document")

    def test_download_headers_and_local_post_guard(self) -> None:
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/fonts/zcool/download", method="HEAD")
        with urllib.request.urlopen(request, timeout=5) as response:
            self.assertEqual(response.headers["Content-Disposition"], "attachment; filename*=UTF-8''ZCOOLKuaiLe.ttf")
            self.assertEqual(response.headers["Content-Length"], "1514968")

        connection = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request("POST", "/api/prepare", body="{}", headers={"Host": "evil.example", "Content-Type": "application/json"})
            response = connection.getresponse()
            self.assertEqual(response.status, 403)
            self.assertIn("只接受", response.read().decode("utf-8"))
        finally:
            connection.close()

    def test_weights_endpoint_enqueues_declaration_for_requested_font(self) -> None:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/fonts/pingfang/weights",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 202)
            payload = json.loads(response.read())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["job"]["font_id"], "pingfang")
        self.assertEqual(payload["job"]["kind"], "weights")


if __name__ == "__main__":
    unittest.main()
