from __future__ import annotations

import re
import shlex
import tempfile
import time
from pathlib import Path
from typing import Any

from . import __version__
from .adb import AdbClient, AdbError, DeviceManager, DeviceService
from .catalog import FONT_BY_ID, font_path, public_fonts, sha256_file
from .config import (
    APK_DIR,
    APP_NAME,
    CACHE_DIR,
    OPENDIY_PACKAGE,
    SHIZUKU_PACKAGE,
)
from .jobs import Job, JobManager
from .weights import WeightMetadataError, opendiy_local_id, patch_metadata, weight_declaration

THEME_DATA_DIR = "/storage/emulated/0/Android/data/com.android.thememanager/files/MIUI/theme/.data"

APPS: dict[str, dict[str, Any]] = {
    "shizuku": {
        "id": "shizuku",
        "package": SHIZUKU_PACKAGE,
        "name": "Shizuku Next",
        "version": "14.0.48-next",
        "file": "shizuku-next.apk",
        "sha256": "b626115740e689af3e67ebc61e659e6ea2b3072ba0ab46f937b5e30e03112da2",
        "component": "moe.shizuku.privileged.api/moe.shizuku.manager.MainActivity",
        "note": "Android 17 适配的 Shizuku 分支。与官方版签名不同，安装前需先卸载官方 Shizuku。",
        "url": "https://github.com/rushiranpise/Shizuku-Next",
    },
    "opendiy": {
        "id": "opendiy",
        "package": OPENDIY_PACKAGE,
        "name": "OpenDIYFont",
        "version": "1.4.10",
        "file": "OpenDIYFont-v1.4.10-release.apk",
        "sha256": "32b56008c24bb26ca37eb7453acd5ba4e24ba3e6642a8e62c6929aeba1048591",
        "component": "com.opendiyfont.app/.MainActivity",
        "note": "源码可见的字体注入器。首次应用时会弹出 Shizuku 授权，之后由系统主题管理器完成应用。",
        "url": "https://github.com/aonzey/OpenDIYFont",
    },
}


class Toolbox:
    def __init__(
        self,
        adb: AdbClient | None = None,
        devices: DeviceManager | None = None,
        jobs: JobManager | None = None,
    ) -> None:
        self.adb = adb or AdbClient()
        self.devices = devices or DeviceManager(self.adb)
        self.jobs = jobs or JobManager(max_workers=1)
        self.state = DeviceService(self.adb, self.devices)

    # ---------- read-only ----------
    def overview(self) -> dict[str, Any]:
        device = self.state.snapshot()
        return {
            "app": {"name": APP_NAME, "version": __version__},
            "adb": {"available": self.adb.available, "path": str(self.adb.path) if self.adb.path else None},
            "device": device,
            "fonts": public_fonts(),
            "jobs": self.jobs.recent(5),
        }

    def apps(self) -> list[dict[str, Any]]:
        result = []
        for app in APPS.values():
            path = APK_DIR / app["file"]
            result.append({**app, "ready": path.is_file(), "size": path.stat().st_size if path.is_file() else 0})
        return result

    # ---------- low-level operations used inside jobs ----------
    def _installed_version(self, serial: str, package: str) -> str | None:
        output = self.adb.shell(
            serial,
            f'dumpsys package {package} 2>/dev/null | grep -m1 "versionName="',
            timeout=15,
            check=False,
        )
        if "versionName=" in output:
            return output.split("versionName=", 1)[1].strip().split()[0]
        return None

    def _install_app(self, serial: str, app: dict[str, Any], job: Job) -> None:
        package = app["package"]
        apk = APK_DIR / app["file"]
        if not apk.is_file():
            raise AdbError(f"缺少 {app['name']} 安装包：{apk}")
        expected = app.get("sha256")
        if expected and sha256_file(apk) != expected:
            raise AdbError(f"{app['name']} 安装包校验失败，已停止安装。请重新获取官方安装包。")
        installed = self._installed_version(serial, package)
        if installed == app["version"]:
            job.log(f"{app['name']} {installed} 已安装，跳过。")
            return
        if installed:
            job.log(f"发现 {app['name']} {installed}，将升级到 {app['version']}。")
        else:
            job.log(f"正在安装 {app['name']} {app['version']}…")
        try:
            self.adb.install(serial, apk)
        except AdbError as exc:
            message = str(exc)
            if "UPDATE_INCOMPATIBLE" in message or "signatures do not match" in message:
                if package == SHIZUKU_PACKAGE:
                    raise AdbError(
                        "Shizuku Next 与已安装的 Shizuku 签名不同。请先备份并卸载官方 Shizuku，再重新点击“一键准备”。"
                    ) from exc
                raise AdbError("OpenDIYFont 的安装签名与旧版本冲突，请先卸载旧版本后再安装。") from exc
            raise
        job.log(f"{app['name']} 安装成功。", "success")
        self.state.invalidate()

    def _ensure_shizuku_running(self, serial: str, job: Job) -> bool:
        def running() -> bool:
            output = self.adb.shell(serial, "ps -A", timeout=15, check=False)
            return "shizuku_server" in output

        if running():
            job.log("Shizuku 服务已经在运行。")
            return False
        job.log("正在通过无线 ADB 启动 Shizuku 服务…")
        dump = self.adb.shell(
            serial,
            f"dumpsys package {SHIZUKU_PACKAGE} | grep -m1 'codePath='",
            timeout=15,
        )
        if "codePath=" not in dump:
            raise AdbError("找不到 Shizuku Next。请先安装后再启动。")
        code_path = dump.split("codePath=", 1)[1].strip()
        binary = f"{code_path}/lib/arm64/libshizuku.so"
        output = self.adb.shell(serial, shlex.quote(binary), timeout=35, check=False)
        time.sleep(0.8)
        if not running():
            detail = output.strip() or "进程未出现"
            raise AdbError(f"Shizuku 没有成功启动（{detail}）。请确认手机已解锁、开发者选项与无线调试仍开启。")
        if output.strip():
            first_line = output.strip().splitlines()[-1][:180]
            job.log(f"Shizuku 返回：{first_line}")
        job.log("Shizuku 服务已启动。", "success")
        self.state.invalidate()
        return True

    # ---------- jobs ----------
    def prepare_environment(self) -> Job:
        def operation(job: Job) -> dict[str, Any]:
            serial = self.devices.require_serial()
            job.update(progress=5, message="检查手机连接")
            job.log(f"已连接 {serial}")
            for index, key in enumerate(("shizuku", "opendiy")):
                job.update(progress=12 + index * 30, message=f"准备 {APPS[key]['name']}")
                self._install_app(serial, APPS[key], job)
            job.update(progress=78, message="启动 Shizuku")
            self._ensure_shizuku_running(serial, job)
            job.update(progress=96, message="复核状态")
            snapshot = self.state.snapshot(force=True)
            if not snapshot.get("shizuku", {}).get("running"):
                job.log("启动后暂未看到服务，请查看手机授权提示。", "warn")
            return {
                "summary": "运行环境已准备完成",
                "serial": serial,
                "shizuku_running": bool(snapshot.get("shizuku", {}).get("running")),
                "opendiy_installed": bool(snapshot.get("opendiy", {}).get("installed")),
            }

        return self.jobs.start("prepare", "一键准备运行环境", operation)

    def install_apps(self) -> Job:
        def operation(job: Job) -> dict[str, Any]:
            serial = self.devices.require_serial()
            job.update(progress=10, message="安装手机端组件")
            for index, key in enumerate(("shizuku", "opendiy")):
                job.update(progress=20 + index * 35, message=f"安装 {APPS[key]['name']}")
                self._install_app(serial, APPS[key], job)
            self.state.snapshot(force=True)
            return {"summary": "手机端组件已就绪"}

        return self.jobs.start("install", "安装手机端组件", operation)

    def start_shizuku(self) -> Job:
        def operation(job: Job) -> dict[str, Any]:
            serial = self.devices.require_serial()
            job.update(progress=20, message="启动 Shizuku 服务")
            started = self._ensure_shizuku_running(serial, job)
            return {"summary": "Shizuku 已启动" if started else "Shizuku 本来就在运行"}

        return self.jobs.start("shizuku", "启动 Shizuku", operation)

    def send_font(self, font_id: str) -> Job:
        font = FONT_BY_ID.get(font_id)
        if not font:
            raise AdbError("没有这款字体。")

        def operation(job: Job) -> dict[str, Any]:
            local = font_path(font_id)
            if not local.is_file():
                raise AdbError(f"本地缺少字体文件：{local.name}")
            expected = font.get("sha256")
            if expected and sha256_file(local) != expected:
                raise AdbError(f"{font['name']} 本地文件校验失败，已停止传输。")
            serial = self.devices.require_serial()
            snapshot = self.state.snapshot(force=True)
            if not snapshot.get("opendiy", {}).get("installed"):
                raise AdbError("手机上还没有 OpenDIYFont。请先在“连接与部署”里点击“一键准备”。")
            job.update(progress=12, message="创建手机下载目录")
            # Put fonts directly in the public Downloads directory: Xiaomi's
            # DocumentsUI file picker indexes this root and shows the file in
            # "最近" / "下载" immediately. Subfolders may stay hidden by the
            # font-only MIME filter until a separate media scan indexes them.
            remote_dir = "/sdcard/Download"
            remote = f"{remote_dir}/{font['filename']}"
            self.adb.shell(serial, f"mkdir -p {shlex.quote(remote_dir)}", timeout=15)
            job.log(f"正在通过{snapshot.get('transport', 'ADB')}传输 {font['name']}（{round(local.stat().st_size / 1_000_000)} MB）…")
            job.update(progress=30, message="正在传输字体文件")
            self.adb.push(serial, local, remote, timeout=300)
            job.update(progress=80, message="打开 OpenDIYFont")
            job.log(f"文件已送达：{remote}")
            self.adb.launch(serial, "com.opendiyfont.app/.MainActivity", timeout=25)
            job.log("OpenDIYFont 已打开。请按屏幕指引导入并应用；需要时可在 FoldKit 里查看手机画面。")
            self.state.invalidate()
            return {
                "summary": f"「{font['name']}」已发送到手机",
                "font_id": font_id,
                "font_name": font["name"],
                "remote_path": remote,
                "show_guide": True,
            }

        return self.jobs.start("font", f"发送「{font['name']}」到手机", operation)

    def send_mtz(self, font_id: str) -> Job:
        font = FONT_BY_ID.get(font_id)
        if not font:
            raise AdbError("没有这款字体。")
        archive = font.get("mtz")
        if not archive:
            raise AdbError("这款字体没有对应的 MTZ 主题包。")

        def operation(job: Job) -> dict[str, Any]:
            local = CACHE_DIR / archive
            if not local.is_file():
                raise AdbError(f"本地缺少主题包：{local.name}")
            serial = self.devices.require_serial()
            remote_dir = "/sdcard/Download/FoldKit/Themes"
            remote = f"{remote_dir}/{archive}"
            job.update(progress=15, message="推送 MTZ 主题包")
            self.adb.shell(serial, f"mkdir -p {shlex.quote(remote_dir)}", timeout=15)
            job.log(f"正在推送 {archive} 到手机的 FoldKit/Themes 目录…")
            self.adb.push(serial, local, remote, timeout=180)
            job.log("主题包已送达。它可供 HyperTheme / Themetool 等工具手动导入；本操作不会更改当前字体。")
            return {
                "summary": f"「{font['name']}」MTZ 已发送到手机",
                "font_id": font_id,
                "remote_path": remote,
            }

        return self.jobs.start("mtz", f"发送「{font['name']}」MTZ", operation)

    def declare_font_weights(self, font_id: str) -> Job:
        """Make HyperOS expose a variable font's weights after OpenDIYFont import."""
        font = FONT_BY_ID.get(font_id)
        if not font:
            raise AdbError("没有这款字体。")
        weights = font.get("weight_values") or []
        if not weights:
            raise AdbError("这款字体是静态字体，没有可变字重可以声明。")
        declaration = weight_declaration(weights)

        def operation(job: Job) -> dict[str, Any]:
            local = font_path(font_id)
            if not local.is_file():
                raise AdbError(f"本地缺少字体文件：{local.name}")
            expected = font.get("sha256")
            if expected and sha256_file(local) != expected:
                raise AdbError(f"{font['name']} 本地文件校验失败，已停止修改。")
            serial = self.devices.require_serial()
            snapshot = self.state.snapshot(force=True)
            if not snapshot.get("opendiy", {}).get("installed"):
                raise AdbError("手机上还没有 OpenDIYFont。请先在“连接与部署”里点击“一键准备”。")
            local_id = opendiy_local_id(local)
            job.log(f"OpenDIYFont 资源 ID：{local_id}")
            content = f"{THEME_DATA_DIR}/content/fonts/{local_id}.mrc"
            remote_size = self.adb.shell(
                serial,
                f"wc -c < {shlex.quote(content)} 2>/dev/null || true",
                timeout=15,
                check=False,
            ).strip()
            if remote_size != str(local.stat().st_size):
                raise AdbError(
                    f"还没找到手机上的「{font['name']}」字体资源。请先发送字体，在 OpenDIYFont 里导入并应用一次，再点「启用多字重」。"
                )

            job.update(progress=28, message="检查 OpenDIYFont 的主题元数据")
            staged: list[tuple[str, str, bytes, bool]] = []
            for kind in ("theme", "fonts"):
                remote = f"{THEME_DATA_DIR}/meta/{kind}/{local_id}.mrm"
                result = self.adb.run(
                    ["exec-out", "cat", remote],
                    serial=serial,
                    timeout=20,
                    binary=True,
                )
                if result.returncode != 0 or not result.stdout:
                    raise AdbError(
                        f"手机上的 {kind} 字体元数据尚不存在。请先在 OpenDIYFont 里导入并应用这款字体。"
                    )
                try:
                    payload, changed = patch_metadata(result.stdout, local_id, weights)
                except WeightMetadataError as exc:
                    raise AdbError(str(exc)) from exc
                staged.append((kind, remote, payload, changed))

            changed = [entry for entry in staged if entry[3]]
            job.update(progress=52, message="写入可变字重声明")
            if changed:
                with tempfile.TemporaryDirectory(prefix="foldkit-weights-") as tmp:
                    for kind, remote, payload, _ in changed:
                        staged_file = Path(tmp) / f"{kind}.mrm"
                        staged_file.write_bytes(payload)
                        self.adb.push(serial, staged_file, remote, timeout=30)
                        self.adb.shell(serial, f"chmod 660 {shlex.quote(remote)}", timeout=15, check=False)
                job.log(f"已写入 {len(weights)} 个字重：{declaration}", "success")
            else:
                job.log("字重声明已经完整，无需重复写入。")

            job.update(progress=78, message="打开字体详情页")
            uri = f"ViewLocalResource://view.local.resource#{local_id}"
            theme_page_opened = False
            try:
                completed = self.adb.run(
                    [
                        "shell", "am", "start", "-W",
                        "-a", "android.intent.action.VIEW",
                        "-d", uri,
                        "-p", "com.android.thememanager",
                        "--es", "REQUEST_RESOURCE_CODE", "fonts",
                        "--ez", "REQUEST_APPLY_EVENT", "true",
                        "-c", "android.intent.category.DEFAULT",
                        "-f", "0x10008000",
                    ],
                    serial=serial,
                    timeout=25,
                )
                output = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
                theme_page_opened = (
                    completed.returncode == 0 and "Status: ok" in output and "Error:" not in output
                )
                if theme_page_opened:
                    activity = next(
                        (line.split("Activity:", 1)[1].strip() for line in output.splitlines() if line.startswith("Activity:")),
                        "主题字体详情页",
                    )
                    job.log(f"已打开 {activity}。请点底部「应用」，让系统载入新的字重声明。")
                else:
                    job.log(f"系统主题页没有打开：{output[:160] or '无返回信息'}", "warn")
            except AdbError as exc:
                job.log(f"打开系统主题页失败：{exc}", "warn")
            if not theme_page_opened:
                self.adb.launch(serial, APPS["opendiy"]["component"], timeout=25)
                job.log("已打开 OpenDIYFont。请点这款字体的「应用」，再在主题详情页点「应用」。", "warn")
            job.log("应用后到 设置 → 显示与亮度 → 字体样式和大小，拖动「粗细」测试。", "success")
            job.update(progress=100, message="字重声明完成")
            return {
                "summary": (
                    f"「{font['name']}」已声明 {len(weights)} 个字重；在手机主题页点「应用」"
                    if changed
                    else f"「{font['name']}」字重已就绪；在手机主题页点「应用」"
                ),
                "font_id": font_id,
                "font_name": font["name"],
                "local_id": local_id,
                "weights": weights,
                "changed": bool(changed),
                "theme_page_opened": theme_page_opened,
            }

        return self.jobs.start("weights", f"为「{font['name']}」启用多字重", operation)

    # ---------- short operations ----------
    def reconnect(self) -> dict[str, Any]:
        if not self.adb.available:
            raise AdbError("没有找到 adb。请先安装 Android SDK Platform-Tools。")
        results = self.devices.reconnect()
        self.state.invalidate()
        connected = any(item["ok"] for item in results)
        if not results:
            raise AdbError("没有发现无线调试连接服务。请确认手机与 Mac 在同一 Wi-Fi，且“无线调试”页面保持打开。")
        return {"connected": connected, "results": results, "device": self.state.snapshot(force=True)}

    def pair(self, host: str, port: str, code: str) -> dict[str, Any]:
        result = self.devices.pair_and_connect(host, port, code)
        self.state.invalidate()
        result["device"] = self.state.snapshot(force=True)
        return result

    def select(self, serial: str) -> dict[str, Any]:
        self.devices.select(serial)
        self.state.invalidate()
        return self.state.snapshot(force=True)

    def screen_png(self) -> bytes:
        serial = self.devices.require_serial()
        return self.adb.screen_png(serial)

    def launch_app(self, app_id: str) -> dict[str, Any]:
        app = APPS.get(app_id)
        if not app:
            raise AdbError("未知应用。")
        serial = self.devices.require_serial()
        self.adb.launch(serial, app["component"])
        return {"ok": True, "app": app_id}
