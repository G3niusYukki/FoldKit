from __future__ import annotations

import json
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from .config import (
    OPENDIY_PACKAGE,
    RUNTIME_DIR,
    SHIZUKU_PACKAGE,
    THEME_MANAGER_PACKAGE,
    THEMETOOL_PACKAGE,
    find_adb,
)

EXPECTED_VERSIONS = {
    SHIZUKU_PACKAGE: "14.0.48-next",
    OPENDIY_PACKAGE: "1.4.10",
}

PROP_KEYS = (
    "ro.product.model",
    "ro.product.device",
    "ro.product.brand",
    "ro.build.version.release",
    "ro.build.version.sdk",
    "ro.build.display.id",
    "ro.build.version.incremental",
    "ro.mi.os.version.name",
    "ro.mi.os.version.incremental",
    "ro.miui.ui.version.name",
    "ro.product.cpu.abi",
)

KNOWN_MODELS = {"2608BPX34C": "小米 18 Fold", "lhasa": "小米 18 Fold"}


class AdbError(RuntimeError):
    """A readable failure from an adb command."""


class AdbClient:
    def __init__(self, adb_path: str | Path | None = None) -> None:
        self.path = Path(adb_path) if adb_path else find_adb()

    @property
    def available(self) -> bool:
        return self.path is not None and self.path.is_file()

    def _argv(self, args: list[str], serial: str | None = None) -> list[str]:
        if not self.available:
            raise AdbError("没有找到 adb。请先安装 Android SDK Platform-Tools，或在启动时设置 ADB_PATH。")
        prefix = [str(self.path)]
        if serial:
            prefix += ["-s", serial]
        return prefix + args

    def run(
        self,
        args: list[str],
        *,
        serial: str | None = None,
        timeout: float = 30,
        check: bool = False,
        binary: bool = False,
    ) -> subprocess.CompletedProcess:
        argv = self._argv(args, serial)
        try:
            completed = subprocess.run(
                argv,
                capture_output=True,
                text=not binary,
                encoding=None if binary else "utf-8",
                errors=None if binary else "replace",
                timeout=timeout,
                check=False,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise AdbError(f"adb 操作超时（{timeout:g} 秒）：{' '.join(args[:2])}") from exc
        except OSError as exc:
            raise AdbError(f"无法运行 adb：{exc}") from exc
        if check and completed.returncode != 0:
            detail = completed.stderr or completed.stdout or ""
            if isinstance(detail, bytes):
                detail = detail.decode("utf-8", "replace")
            raise AdbError(f"adb 失败：{str(detail).strip() or '未知错误'}")
        return completed

    def shell(self, serial: str, script: str, *, timeout: float = 30, check: bool = True) -> str:
        completed = self.run(["shell", script], serial=serial, timeout=timeout, check=False)
        stdout = (completed.stdout or "").strip()
        stderr = (completed.stderr or "").strip()
        if check and completed.returncode != 0:
            raise AdbError(stderr or stdout or f"手机上执行命令失败（退出码 {completed.returncode}）")
        return stdout

    def devices(self) -> list[dict[str, str]]:
        out = self.run(["devices"], timeout=10, check=True).stdout
        found: list[dict[str, str]] = []
        for line in out.splitlines():
            line = line.strip()
            if not line or line.startswith("List of devices"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                found.append({"serial": parts[0], "state": parts[1]})
        return found

    def mdns_services(self) -> list[dict[str, str]]:
        try:
            out = self.run(["mdns", "services"], timeout=10, check=True).stdout
        except AdbError:
            return []
        services: list[dict[str, str]] = []
        pattern = re.compile(r"(\S+\._adb-tls-(connect|pairing)\._tcp)\s+(\S+)")
        for line in out.splitlines():
            match = pattern.search(line)
            if match:
                services.append(
                    {
                        "name": match.group(1),
                        "kind": match.group(2),
                        "address": match.group(3),
                    }
                )
        return services

    def connect(self, address: str, timeout: float = 15) -> tuple[bool, str]:
        completed = self.run(["connect", address], timeout=timeout)
        text = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
        ok = completed.returncode == 0 and ("connected to" in text.lower()) and "cannot" not in text.lower()
        return ok, text

    def pair(self, address: str, code: str, timeout: float = 30) -> tuple[bool, str]:
        completed = self.run(["pair", address, code], timeout=timeout)
        text = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
        ok = completed.returncode == 0 and "successfully paired" in text.lower()
        return ok, text

    def install(self, serial: str, apk: Path, timeout: float = 180) -> str:
        completed = self.run(["install", "-r", str(apk)], serial=serial, timeout=timeout)
        text = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
        if completed.returncode != 0 or "Failure" in text or "Success" not in text:
            raise AdbError(text or "APK 安装失败")
        return text

    def push(self, serial: str, local: Path, remote: str, timeout: float = 300) -> str:
        completed = self.run(["push", str(local), remote], serial=serial, timeout=timeout)
        text = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
        if completed.returncode != 0:
            raise AdbError(text or "文件传输失败")
        return text

    def launch(self, serial: str, component: str, timeout: float = 20) -> str:
        completed = self.run(["shell", "am", "start", "-W", "-n", component], serial=serial, timeout=timeout)
        text = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
        if completed.returncode != 0 or "Error:" in text or "does not exist" in text:
            raise AdbError(text or "无法打开手机上的应用")
        return text

    def screen_png(self, serial: str, timeout: float = 15) -> bytes:
        completed = self.run(["exec-out", "screencap", "-p"], serial=serial, timeout=timeout, binary=True)
        if completed.returncode != 0 or not completed.stdout:
            raise AdbError("读取手机画面失败；请确认手机已解锁并保持连接。")
        # Android 17 may print a "[Warning] Multiple displays were detected"
        # line to stdout before the image bytes. Hand the browser only the PNG.
        signature = b"\x89PNG\r\n\x1a\n"
        start = completed.stdout.find(signature)
        if start < 0:
            raise AdbError("手机返回了无法识别的画面格式；请解锁手机后重试。")
        return completed.stdout[start:]


class DeviceManager:
    """Selects one online adb transport and remembers the user's choice."""

    def __init__(self, adb: AdbClient, state_file: Path | None = None) -> None:
        self.adb = adb
        self.state_file = state_file or (RUNTIME_DIR / "selected-device.json")
        self.preferred: str | None = None
        try:
            data = json.loads(self.state_file.read_text(encoding="utf-8"))
            if isinstance(data.get("serial"), str):
                self.preferred = data["serial"]
        except (FileNotFoundError, ValueError, OSError):
            pass

    def _save(self) -> None:
        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            self.state_file.write_text(json.dumps({"serial": self.preferred}, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def select(self, serial: str) -> None:
        online = [item["serial"] for item in self.adb.devices() if item["state"] == "device"]
        if serial not in online:
            raise AdbError("这台设备当前不在线，请重新连接后再试。")
        self.preferred = serial
        self._save()

    def active_serial(self, devices: list[dict[str, str]] | None = None) -> str | None:
        devices = devices if devices is not None else self.adb.devices()
        online = [item["serial"] for item in devices if item["state"] == "device"]
        if not online:
            return None
        if self.preferred in online:
            return self.preferred
        self.preferred = online[0]
        self._save()
        return self.preferred

    def require_serial(self) -> str:
        serial = self.active_serial()
        if not serial:
            raise AdbError("没有在线的手机。请先开启无线调试并连接 FoldKit。")
        return serial

    def reconnect(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        services = [item for item in self.adb.mdns_services() if item["kind"] == "connect"]
        for service in services:
            ok, message = self.adb.connect(service["address"])
            results.append({**service, "ok": ok, "message": message})
        return results

    def pair_and_connect(self, host: str, port: str, code: str) -> dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9_.\-:]+", host):
            raise AdbError("主机地址格式不正确。")
        if not re.fullmatch(r"\d{1,5}", port) or not (1 <= int(port) <= 65535):
            raise AdbError("端口格式不正确。")
        if not re.fullmatch(r"\d{6}", code):
            raise AdbError("无线调试配对码应为 6 位数字。")
        ok, message = self.adb.pair(f"{host}:{port}", code)
        if not ok:
            raise AdbError(message or "配对失败，请重新生成配对码后再试。")
        time.sleep(1)
        connects = self.reconnect()
        return {"paired": True, "message": message, "connects": connects}


def _parse_kv(text: str, prefix: str) -> dict[str, str]:
    result: dict[str, str] = {}
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)=(.*)$")
    for line in text.splitlines():
        match = pattern.match(line.strip())
        if match:
            result[PROP_KEYS[int(match.group(1))]] = match.group(2).strip()
    return result


def _parse_packages(text: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("@@PKG:"):
            current = line[len("@@PKG:") :]
            result[current] = {"installed": False, "version": None, "code_path": None}
        elif current and line.startswith("versionName="):
            result[current]["version"] = line.split("=", 1)[1]
            result[current]["installed"] = True
        elif current and line.startswith("codePath="):
            result[current]["code_path"] = line.split("=", 1)[1]
    return result


class DeviceService:
    def __init__(self, adb: AdbClient, manager: DeviceManager) -> None:
        self.adb = adb
        self.manager = manager
        self._lock = threading.Lock()
        self._cache: dict[str, Any] | None = None
        self._cache_at = 0.0
        self._cache_serial: str | None = None

    def _collect(self, serial: str, devices: list[dict[str, str]]) -> dict[str, Any]:
        script = "; ".join(
            f"printf 'FK{index}='; getprop {key}; echo" for index, key in enumerate(PROP_KEYS)
        )
        props_text = self.adb.shell(serial, script, timeout=15)
        props = _parse_kv(props_text, "FK")
        battery_text = self.adb.shell(serial, "dumpsys battery", timeout=15)
        battery: dict[str, Any] = {}
        for key, pattern in (
            ("level", r"level:\s*(\d+)"),
            ("temperature", r"temperature:\s*(\d+)"),
            ("status", r"status:\s*(\d+)"),
        ):
            match = re.search(pattern, battery_text)
            if match:
                battery[key] = int(match.group(1))
        if "temperature" in battery:
            battery["temperature_c"] = round(battery["temperature"] / 10, 1)
        battery["status_label"] = {
            2: "充电中",
            3: "使用电池",
            4: "未充电",
            5: "已充满",
        }.get(battery.get("status"), "未知")

        storage_text = self.adb.shell(serial, "df -k /data", timeout=15)
        storage: dict[str, Any] = {}
        for line in reversed(storage_text.splitlines()):
            columns = line.split()
            if len(columns) >= 6 and columns[1].isdigit() and columns[3].isdigit():
                total_kb = int(columns[1])
                available_kb = int(columns[3])
                if total_kb > 0:
                    storage = {
                        "total_gb": round(total_kb / 1024 / 1024, 1),
                        "available_gb": round(available_kb / 1024 / 1024, 1),
                        "used_percent": round(float(columns[4].rstrip("%")), 1)
                        if columns[4].rstrip("%").replace(".", "", 1).isdigit()
                        else round((1 - available_kb / total_kb) * 100),
                    }
                    break

        ps_text = self.adb.shell(serial, "ps -A", timeout=15)
        process_names = {line.split()[-1] for line in ps_text.splitlines() if line.strip()}
        process_names |= {line.split()[8] for line in ps_text.splitlines() if len(line.split()) > 8}

        packages_script = (
            "for p in "
            + " ".join([SHIZUKU_PACKAGE, OPENDIY_PACKAGE, THEMETOOL_PACKAGE, THEME_MANAGER_PACKAGE])
            + '; do echo "@@PKG:$p"; dumpsys package $p 2>/dev/null | grep -E "versionName=|codePath=" | head -2; done'
        )
        packages = _parse_packages(self.adb.shell(serial, packages_script, timeout=20))

        model = props.get("ro.product.model", "Android 设备")
        codename = props.get("ro.product.device", "")
        name = KNOWN_MODELS.get(model) or KNOWN_MODELS.get(codename) or f"{props.get('ro.product.brand', '')} {model}".strip()
        os_version = (
            props.get("ro.mi.os.version.incremental")
            or props.get("ro.build.version.incremental")
            or props.get("ro.build.display.id")
            or "未知"
        )

        def component(package: str) -> dict[str, Any]:
            data = packages.get(package, {"installed": False, "version": None, "code_path": None})
            expected = EXPECTED_VERSIONS.get(package)
            return {
                "installed": bool(data.get("installed")),
                "version": data.get("version"),
                "code_path": data.get("code_path"),
                "expected": expected,
                "current": bool(data.get("installed") and (expected is None or data.get("version") == expected)),
            }

        shizuku = component(SHIZUKU_PACKAGE)
        shizuku["running"] = "shizuku_server" in process_names
        return {
            "connected": True,
            "serial": serial,
            "transport": "无线 ADB" if ":" in serial else "USB ADB",
            "name": name,
            "model": model,
            "codename": codename,
            "brand": props.get("ro.product.brand", ""),
            "android": props.get("ro.build.version.release", "?"),
            "sdk": props.get("ro.build.version.sdk", "?"),
            "hyperos": props.get("ro.mi.os.version.name", ""),
            "os_version": os_version,
            "build": props.get("ro.build.display.id", ""),
            "abi": props.get("ro.product.cpu.abi", ""),
            "battery": battery,
            "storage": storage,
            "shizuku": shizuku,
            "opendiy": component(OPENDIY_PACKAGE),
            "themetool": component(THEMETOOL_PACKAGE),
            "theme_manager": component(THEME_MANAGER_PACKAGE),
            "devices": devices,
        }

    def snapshot(self, force: bool = False) -> dict[str, Any]:
        with self._lock:
            now = time.monotonic()
            if not force and self._cache is not None and now - self._cache_at < 2.0:
                return self._cache
            try:
                devices = self.adb.devices()
            except AdbError as exc:
                return {"connected": False, "devices": [], "error": str(exc)}
            serial = self.manager.active_serial(devices)
            if not serial:
                snapshot = {
                    "connected": False,
                    "devices": devices,
                    "error": "没有在线的设备。请在手机上开启“无线调试”，并确认 Mac 与手机在同一网络。",
                }
                self._cache, self._cache_at, self._cache_serial = snapshot, now, None
                return snapshot
            try:
                snapshot = self._collect(serial, devices)
            except AdbError as exc:
                snapshot = {"connected": False, "devices": devices, "serial": serial, "error": str(exc)}
            self._cache = snapshot
            self._cache_at = now
            self._cache_serial = serial
            return snapshot

    def invalidate(self) -> None:
        with self._lock:
            self._cache = None
