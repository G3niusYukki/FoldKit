from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import signal
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import __version__
from .actions import Toolbox
from .adb import AdbError
from .catalog import FONT_BY_ID, font_path
from .config import APP_NAME, DEFAULT_PORT, FONT_DIR, LICENSE_DIR, RUNTIME_DIR, WEB_DIR, ensure_runtime_dir


class FoldKitHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request: object, client_address: object) -> None:
        """A closing WebView or browser tab is normal; do not dump tracebacks."""
        error = sys.exc_info()[1]
        if isinstance(error, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


def _json_bytes(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = f"FoldKit/{__version__}"
    toolbox: Toolbox

    # -- helpers ---------------------------------------------------------
    def log_message(self, fmt: str, *args: object) -> None:
        if os.environ.get("FOLDKIT_DEBUG"):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status: int, body: bytes, content_type: str, *, no_store: bool = True) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if no_store:
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(status, _json_bytes(payload), "application/json; charset=utf-8")

    def _html(self, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; font-src 'self'",
        )
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _file(self, path: Path, content_type: str | None = None, *, download_name: str | None = None) -> None:
        try:
            data = path.read_bytes()
        except OSError:
            self._json({"ok": False, "error": "文件不存在。"}, 404)
            return
        guessed = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix == ".js":
            guessed = "text/javascript; charset=utf-8"
        elif path.suffix == ".css":
            guessed = "text/css; charset=utf-8"
        elif path.suffix in (".html", ".txt", ".md"):
            guessed += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", guessed)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if download_name:
            encoded = urllib.parse.quote(download_name)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded}")
            self.send_header("Cache-Control", "no-store")
        elif path.suffix == ".png":
            self.send_header("Cache-Control", "public, max-age=3600")
        else:
            self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _local_request_ok(self) -> bool:
        port = self.server.server_address[1]
        host = self.headers.get("Host", "")
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
            return False
        return True

    def _body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("请求长度不正确。") from exc
        if length < 0 or length > 100_000:
            raise ValueError("请求内容过大。")
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValueError("请求内容不是合法 JSON。") from exc
        if not isinstance(value, dict):
            raise ValueError("请求内容必须是对象。")
        return value

    # -- HTTP verbs ------------------------------------------------------
    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        try:
            if path in ("/", "/index.html"):
                self._html((WEB_DIR / "index.html").read_bytes())
                return
            if path.startswith("/assets/"):
                rel = path[len("/assets/") :]
                root = WEB_DIR.resolve()
                target = (WEB_DIR / rel).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    self._json({"ok": False, "error": "Not found"}, 404)
                    return
                self._file(target)
                return
            if path == "/api/ping":
                self._json({"ok": True, "app": APP_NAME, "version": __version__})
                return
            if path == "/api/overview":
                data = self.toolbox.overview()
                data["apps"] = self.toolbox.apps()
                self._json({"ok": True, **data})
                return
            if path == "/api/discover":
                self._discover()
                return
            if path == "/api/screen.png":
                png = self.toolbox.screen_png()
                self._send(200, png, "image/png")
                return
            match = re.fullmatch(r"/api/jobs/([a-f0-9]+)", path)
            if match:
                job = self.toolbox.jobs.get(match.group(1))
                if not job:
                    self._json({"ok": False, "error": "任务不存在或已过期。"}, 404)
                    return
                self._json({"ok": True, "job": job.public()})
                return
            match = re.fullmatch(r"/api/fonts/([a-z0-9-]+)/download", path)
            if match:
                font = FONT_BY_ID.get(match.group(1))
                if not font:
                    self._json({"ok": False, "error": "字体不存在。"}, 404)
                    return
                self._file(font_path(font["id"]), download_name=font["filename"])
                return
            match = re.fullmatch(r"/api/fonts/([a-z0-9-]+)/license", path)
            if match:
                font = FONT_BY_ID.get(match.group(1))
                if not font or not font.get("license_file"):
                    self._json({"ok": False, "error": "许可文件不存在。"}, 404)
                    return
                target = (LICENSE_DIR / font["license_file"]).resolve()
                if not target.is_relative_to(LICENSE_DIR.resolve()) or not target.is_file():
                    self._json({"ok": False, "error": "许可文件不存在。"}, 404)
                    return
                self._file(target, "text/plain; charset=utf-8")
                return
            self._json({"ok": False, "error": "Not found"}, 404)
        except AdbError as exc:
            self._json({"ok": False, "error": str(exc)}, 422)
        except BrokenPipeError:
            return
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._json({"ok": False, "error": f"服务内部错误：{exc}"}, 500)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        if not self._local_request_ok():
            self._json({"ok": False, "error": "只接受来自本机 FoldKit 页面的请求。"}, 403)
            return
        try:
            body = self._body()
            if path == "/api/prepare":
                job = self.toolbox.prepare_environment()
                self._json({"ok": True, "job": job.public()}, 202)
                return
            if path == "/api/install":
                job = self.toolbox.install_apps()
                self._json({"ok": True, "job": job.public()}, 202)
                return
            if path == "/api/shizuku/start":
                job = self.toolbox.start_shizuku()
                self._json({"ok": True, "job": job.public()}, 202)
                return
            match = re.fullmatch(r"/api/fonts/([a-z0-9-]+)/send", path)
            if match:
                job = self.toolbox.send_font(match.group(1))
                self._json({"ok": True, "job": job.public()}, 202)
                return
            match = re.fullmatch(r"/api/fonts/([a-z0-9-]+)/send-mtz", path)
            if match:
                job = self.toolbox.send_mtz(match.group(1))
                self._json({"ok": True, "job": job.public()}, 202)
                return
            match = re.fullmatch(r"/api/fonts/([a-z0-9-]+)/weights", path)
            if match:
                job = self.toolbox.declare_font_weights(match.group(1))
                self._json({"ok": True, "job": job.public()}, 202)
                return
            if path == "/api/device/reconnect":
                self._json({"ok": True, **self.toolbox.reconnect()})
                return
            if path == "/api/device/pair":
                result = self.toolbox.pair(
                    str(body.get("host", "")).strip(),
                    str(body.get("port", "")).strip(),
                    str(body.get("code", "")).strip(),
                )
                self._json({"ok": True, **result})
                return
            if path == "/api/device/select":
                result = self.toolbox.select(str(body.get("serial", "")))
                self._json({"ok": True, "device": result})
                return
            if path == "/api/apps/launch":
                self._json(self.toolbox.launch_app(str(body.get("app", ""))))
                return
            if path == "/api/shutdown":
                self._json({"ok": True, "message": "FoldKit 正在退出。"})
                if hasattr(self.server, "request_shutdown"):
                    self.server.request_shutdown()  # type: ignore[attr-defined]
                return
            self._json({"ok": False, "error": "Not found"}, 404)
        except ValueError as exc:
            self._json({"ok": False, "error": str(exc)}, 400)
        except AdbError as exc:
            self._json({"ok": False, "error": str(exc)}, 422)
        except BrokenPipeError:
            return
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._json({"ok": False, "error": f"服务内部错误：{exc}"}, 500)

    def _discover(self) -> None:
        try:
            devices = self.toolbox.adb.devices()
            services = self.toolbox.adb.mdns_services()
        except AdbError as exc:
            self._json({"ok": False, "error": str(exc)}, 422)
            return
        online = [item["serial"] for item in devices if item["state"] == "device"]
        self._json(
            {
                "ok": True,
                "devices": devices,
                "online": online,
                "services": services,
                "connected": bool(online),
            }
        )


def _runtime_file() -> Path:
    return RUNTIME_DIR / "server.json"


def _existing_server() -> str | None:
    try:
        data = json.loads(_runtime_file().read_text(encoding="utf-8"))
        url = data.get("url")
        if not isinstance(url, str):
            return None
        with urllib.request.urlopen(url.rstrip("/") + "/api/ping", timeout=0.8) as response:
            info = json.loads(response.read().decode("utf-8"))
        if info.get("app") == APP_NAME:
            return url
    except (OSError, ValueError, Exception):  # noqa: BLE001
        return None
    return None


def _write_runtime(port: int) -> None:
    ensure_runtime_dir()
    _runtime_file().write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "port": port,
                "url": f"http://127.0.0.1:{port}",
                "started_at": time.time(),
                "version": __version__,
            }
        ),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FoldKit — 小米 18 Fold 本机体验工坊")
    parser.add_argument("--port", type=int, default=0, help="本地端口（默认从 5188 起自动选择）")
    parser.add_argument("--open", action="store_true", help="启动后用默认浏览器打开页面")
    parser.add_argument("--no-browser", action="store_true", help="不打开浏览器")
    args = parser.parse_args(argv)

    if args.open and not args.no_browser:
        existing = _existing_server()
        if existing:
            webbrowser.open(existing)
            return 0

    toolbox = Toolbox()
    jobs = toolbox.jobs

    class BoundHandler(Handler):
        pass

    BoundHandler.toolbox = toolbox
    server: FoldKitHTTPServer | None = None
    ports = [args.port] if args.port else list(range(DEFAULT_PORT, DEFAULT_PORT + 10))
    last_error: OSError | None = None
    for port in ports:
        try:
            server = FoldKitHTTPServer(("127.0.0.1", port), BoundHandler)
            break
        except OSError as exc:
            last_error = exc
    if server is None:
        print(f"无法启动 FoldKit 本地服务：{last_error}", file=sys.stderr)
        return 1

    port = server.server_address[1]
    _write_runtime(port)
    url = f"http://127.0.0.1:{port}"
    server.request_shutdown = lambda: threading.Thread(target=server.shutdown, daemon=True).start()  # type: ignore[attr-defined]

    def stop_handler(_signum: int, _frame: object) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop_handler)
    print(f"FoldKit {__version__} 已启动：{url}")
    if args.open and not args.no_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        jobs.shutdown()
        try:
            if json.loads(_runtime_file().read_text(encoding="utf-8")).get("pid") == os.getpid():
                _runtime_file().unlink(missing_ok=True)
        except (OSError, ValueError):
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
