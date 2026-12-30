# FoldKit

**小米 18 Fold 体验工坊** · 一个在本机运行的 macOS 玩机工具箱。

[![Tests](https://github.com/G3niusYukki/FoldKit/actions/workflows/tests.yml/badge.svg)](https://github.com/G3niusYukki/FoldKit/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

把挑好的字体送进手机、一键准备 Shizuku Next 与 OpenDIYFont、在 Mac 上直接看手机画面——不用再复制一长串 adb 命令，也不会把任何数据发送到云端。

![FoldKit 总览](docs/overview.png)

> 当前实机验证环境：Xiaomi 18 Fold（`lhasa` / 2608BPX34C），HyperOS `OS4.0.100.3.XPNCNXM`，Android 17，macOS 27.4。
> 这是一款**本地个人工具**，不是通用刷机/越狱软件。界面目前以中文为主。

## 获取与初始化

### 0. 准备环境

- macOS 12 或更高版本；想用原生窗口需要 Xcode Command Line Tools（`swiftc`）。
- Python 3.11 或更高版本。
- Android SDK Platform-Tools（`adb`），并在手机上开启「开发者选项 → 无线调试」。
- 首次初始化需要联网，从各项目的 GitHub Release 获取开源字体和组件包。

```bash
git clone https://github.com/G3niusYukki/FoldKit.git
cd FoldKit
./setup.sh
```

`setup.sh` 会完成三件事：创建 `.venv` 并安装依赖；运行 `scripts/fetch_assets.py` 下载并校验 5 款 OFL 字体和 2 个 APK；在 macOS 找到 `swiftc` 时编译 `FoldKit.app`。

仓库不提交 `.venv/`、`cache/`、`runtime/` 和构建出的 `FoldKit.app/`，它们都在初始化时于本地生成。没有 `swiftc` 时也可以运行，`FoldKit.command` 会改用浏览器界面。

### 1. 打开

`./setup.sh` 完成后，双击项目根目录里的 **`FoldKit.app`**。

- 应用会自己启动本地 Python 服务（运行期只用标准库），自动寻找空闲端口（默认 `5188`），然后在内置 WebView 中打开页面。
- 页面只监听 `127.0.0.1`，不向局域网开放。
- 关闭 FoldKit 窗口或按 `⌘Q` 时，应用启动的服务会一起退出。
- 如果更习惯浏览器，也可以双击 `FoldKit.command`：会打开 `FoldKit.app`；如果 app 不存在，则退回终端模式运行本地服务并打开默认浏览器。

### 2. 第一次准备（只需一次）

前提：Mac 已安装 Android SDK Platform-Tools（即 `adb`），手机和 Mac 在同一个 Wi-Fi，手机已开启「开发者选项 → 无线调试」。

1. 解锁手机，打开 **设置 → 更多设置 → 开发者选项 → 无线调试**。
2. 打开 FoldKit，在左侧进入 **连接与部署**。
3. 如果 `adb devices` 已经能看到设备，页面会直接显示“手机已连接”。首次没有连接时，点 **扫描并重连**，FoldKit 会读取 `adb mdns services` 的无线调试地址并逐个连接。
4. 仍然连不上时，展开 **用无线调试配对码连接**，在手机的无线调试页面选择“使用配对码配对设备”，填入 IP、配对端口和 6 位配对码。
5. 回到 **总览**，点 **一键准备**：FoldKit 会安装缺失的组件并启动 Shizuku Next。

> `adb` 的默认查找顺序：`ADB_PATH` 环境变量 → `~/Library/Android/sdk/platform-tools/adb` → `/opt/homebrew/bin/adb` → `/usr/local/bin/adb` → `PATH`。

### 3. 换一款字体

1. 进入 **字体工坊**，挑一款字体。
2. 点 **发送到手机**。FoldKit 会把 `.ttf` 推送到手机的 `Download` 根目录，然后自动打开 OpenDIYFont。
3. 在手机 OpenDIYFont 中：
   - 点右下角 **＋ 导入字体**；
   - 在小米文件选择器切到 **浏览 → 下载**，找到刚送达的文件（也可用右上角搜索文件名），勾选后点 **确定**；
   - 点选刚导入的字体并点 **应用**；
   - 首次会出现 Shizuku 授权，选 **始终允许**；
   - 按系统随后出现的主题 / 字体页面提示，再点一次 **应用**。
4. 回到桌面，界面字体就变了。
5. **可变字体想调粗细**（苹方 UI SC、Noto Sans SC、思源宋体）：完成首次应用并回到桌面后，在 FoldKit 的对应字体卡片上点 **启用多字重**。FoldKit 会检查 OpenDIYFont 写出的主题元数据，补上这款字体真实的字重列表，并打开手机的主题详情页；在手机上再点一次 **应用**，看到「配置成功」即可。之后打开 **设置 → 显示与亮度 → 字体样式和大小**，拖动右侧的「粗细」滑块。静态字体没有这个按钮或不会生效；字体的 `wdth` 宽度轴目前不由系统界面调节。

> **为什么最后几步要自己点？** 系统字体注入涉及 Shizuku 授权和小米主题管理器的最终确认。FoldKit 故意不代替你点授权、不自动批量修改系统页面——这样更安全，也更容易理解每一步。Mac 上的“看手机画面”会以 2 秒间隔截屏显示，只在面板打开时读取，不写入磁盘。

### 4. 恢复默认字体

在手机的 OpenDIYFont 中点 **一键恢复系统默认字体**，按提示确认。已导入的字体记录会保留，可以再次应用。系统会短暂显示默认字体页面，属于正常现象。

**换字体前请先确认自己有可接受的回退方案**。本工具箱在测试时所用的小米 HyperOS Beta 上功能正常，但它依赖小米主题管理器的内部行为，不保证后续 OTA 或正式版一定兼容；出现异常时先恢复默认字体。

## 功能一览

| 功能 | 说明 |
| --- | --- |
| 设备总览 | 型号、HyperOS 版本、Android、电量、温度、存储、无线 ADB 地址、Shizuku 是否运行、组件版本。 |
| 连接与部署 | 4 秒内缓存的实时状态；mDNS 扫描并重连；配对表单；组件安装和 Shizuku 启动；打开 OpenDIYFont / Shizuku。 |
| 字体工坊 | 5 款 OFL 开源字体 + 1 款可选苹方：本地预览、搜索/筛选、TTF 下载、发送到手机、推送 MTZ 给 HyperTheme；为 OpenDIYFont 导入的可变字体补全字重声明，解锁系统的「粗细」滑块。 |
| 应用指南 | 四步导入流程、恢复默认字体方法、可变字重说明、许可与边界。 |
| 玩机地图 | 经调研整理的小米 18 Fold 可折腾项目索引与兼容性/风险标注（FoldNav、HyperPlus、18FoldAspectUnlock、HyperGO、HyperPrivacy、O3 Root 等）。 |
| 手机实时画面 | 通过 ADB 截屏在页面中显示，仅用于对照自己的操作步骤。 |

### 已经做到的部分

- 发送字体：ADB 推送到 `/sdcard/Download/<字体名>.ttf` 并打开 OpenDIYFont。
- 启用多字重：按字体文件里真实存在的 `wght` 实例修补 OpenDIYFont 的两份主题元数据，再打开主题页重新应用；不替换字体文件、不修改系统 APK、不需要 Root。
- 卸载/恢复：由 OpenDIYFont 自带功能完成，FoldKit 不自动点击系统确认。
- `Themetool` 仅在已安装时显示；`HyperTheme` 不在本工具箱内整合（闭源第三方，需另行手动安装）。
- 对 OFL 开源字体，可额外把 MTZ 推送到手机的 `Download/FoldKit/Themes`，作为 HyperTheme 导入备选。

## 真实测试记录（2026-12-30）

- Xiaomi 18 Fold / HyperOS 4.0.100.3.XPNCNXM / Android 17，通过无线 ADB 连接成功。
- Shizuku Next `14.0.48-next` 可启动；OpenDIYFont `1.4.10` 成功导入霞鹜文楷、苹方可变字体并应用到系统。
- **苹方 UI SC**：文件确有 `wght 100–900`、`wdth 80–120` 两条可变轴（默认 `wght=500`）。OpenDIYFont `1.4.10` 写入的 `fontWeight` 为空，最初系统只使用默认 Medium 并提示“当前字体不支持粗细调节”。FoldKit 补上 `100,200,…,900` 声明并重新应用后，HyperOS 4 的系统设置显示可用的「粗细」滑块，拖动后样张确实由细变粗；实机把系统字重键从默认 `50` 调到 `96`，中间档与最粗档的字形笔画明显不同。上游还说明该系统字体由私有格式经系统 API 重建，西文字形不宜单独作为主字体使用。
- 字体经由 `OpenDIYFont -> Shizuku -> Theme Manager` 注入；部分小米文件选择器界面在“最近”列表里不显示子目录中的新文件，因此 FoldKit 选择直接放到 `Download` 根目录。

## 字体与许可

| 字体 | 来源 | 许可 / 注意 |
| --- | --- | --- |
| 苹方 UI SC（PingFang UI SC） | [ACT-02/PingFangUI-VF](https://github.com/ACT-02/PingFangUI-VF) | 上游由 Apple 私有 `PingFangUI.ttc` 经系统 API 提取重建；原始文件仅供学习研究、不得商用。**本仓库不附带 TTF/TTC，也不自动下载。**如需启用，请阅读上游说明并在本地自行准备与 `catalog.py` 校验值一致的字体，再重启 FoldKit。FoldKit 的 `weights.py` 是该字体的字重元数据修补逻辑，不改动原字体文件。 |
| 霞鹜文楷 | [lxgw/LxgwWenKai](https://github.com/lxgw/LxgwWenKai) | SIL OFL 1.1；保留许可文本。 |
| Noto Sans SC | [zhangswings/hyperos-font-mtz](https://github.com/zhangswings/hyperos-font-mtz) | SIL OFL 1.1；默认字重 Thin 100。 |
| Noto Serif SC / 思源宋体 | 同上 | SIL OFL 1.1；默认 ExtraLight 200。 |
| 得意黑 Smiley Sans | [atelier-anchor/smiley-sans](https://github.com/atelier-anchor/smiley-sans) | SIL OFL 1.1。 |
| ZCOOL KuaiLe / 站酷快乐体 | [googlefonts/zcool-kuaile](https://github.com/googlefonts/zcool-kuaile) | SIL OFL 1.1。 |

许可全文保存在 `licenses/`，字体页面每张卡片都有“许可”链接。OFL 字体的 TTF 不随 Git 仓库提交，初始化时从上游 Release 获取；预览图随仓库提供，苹方卡片在没有本地字体时显示占位图。

**代码许可**：本项目原创代码以 [MIT License](LICENSE) 开源。第三方字体、MTZ、APK、名称与商标不属于 MIT 许可范围，仍受各自许可和上游条款约束。

## 组件与致谢

- [Shizuku Next](https://github.com/rushiranpise/Shizuku-Next) `14.0.48-next`：Android 17 可用的 Shizuku 分支（与官方版签名不同，若已安装官方 Shizuku 需先自行卸载）。
- [OpenDIYFont](https://github.com/aonzey/OpenDIYFont) `1.4.10`：开源字体注入器，通过 Shizuku 调用小米主题管理器。
- [hyperos-font-mtz](https://github.com/zhangswings/hyperos-font-mtz)：MTZ 打包与 TTF 来源。
- [PingFangUI-VF](https://github.com/ACT-02/PingFangUI-VF)：苹方可变字体提取项目。

首次运行 `./setup.sh` 时，`scripts/fetch_assets.py` 从上述上游固定版本下载 APK、TTF 与校验值并保存在本地缓存，不会从第三方网盘获取。苹方需要自行准备，脚本不会下载它。

## 项目结构

```text
FoldKit/
├── FoldKit.app/              # ./setup.sh 本地编译的 macOS 原生壳（不提交）
├── FoldKit.command           # 双击启动脚本 / 浏览器回退
├── build_app.sh              # 重新编译原生壳
├── setup.sh                  # 创建 .venv、拉取资源并编译
├── app.py                    # 浏览器方式启动入口
├── LICENSE                   # 本项目代码的 MIT 许可
├── foldkit/                  # Python 服务
│   ├── adb.py                # ADB 封装、mDNS、设备信息与截图
│   ├── actions.py            # 安装、启动 Shizuku、推送字体等任务
│   ├── catalog.py            # 6 款字体目录与元数据
│   ├── weights.py            # 读取 fvar 实例并修补 OpenDIYFont 主题元数据
│   ├── config.py / jobs.py / server.py
├── native/main.swift         # WKWebView 原生壳
├── web/                      # 无构建步骤的单页应用
│   ├── index.html / style.css / app.js
│   └── previews/             # 字体预览图 / 占位图
├── scripts/
│   ├── fetch_assets.py       # 从上游下载并校验开放许可字体和 APK
│   ├── make_icon.py / make_previews.py
├── cache/                    # 本地字体、MTZ、APK（不提交）
├── licenses/                 # 许可文本与苹方上游说明
├── tests/test_foldkit.py     # 字体/APK 校验、ADB 解析、任务与本地 HTTP 测试
├── assets/                   # 应用图标源文件（.icns 构建时生成）
├── docs/                     # README 截图
└── runtime/                  # 运行期日志与服务地址（不提交）
```

## 开发与验证

```bash
# 首次初始化：创建环境、拉取资源并编译原生壳
./setup.sh

# 无需连接手机；会校验已下载的 OFL 字体和 APK 的 SHA-256
.venv/bin/python -m unittest discover -s tests -v

# 重新编译原生壳
./build_app.sh

# 浏览器方式启动本地服务
.venv/bin/python -m foldkit.server --open
```

当前测试共 20 项：5 款 OFL 字体和 2 个 APK 的 SHA-256、可变字体 `fvar` 轴与命名实例校验、主题元数据最小化修补与拒绝越界修改、ADB 输出解析、截图警告前缀处理、设备选择、配对输入校验、推送字体与声明字重任务（ADB mock）、本地 HTTP 路由、CSP、路径穿越与 Host 校验。未提供可选苹方时涉及苹方文件的两项测试会自动跳过。测试不会操作真实手机。GitHub Actions 会在 Linux 上执行初始化和同一套测试。

## 已知限制与安全边界

- **只针对** Xiaomi 18 Fold / HyperOS 4 / Android 17 组合做过实机验证；其他机型可浏览字体但不保证组件或主题管理器兼容。
- 不捆绑 Root/LSPosed 模块，不处理解锁 BL，不提供 Beta 偷渡包；这些高风险操作见应用内“玩机地图”的说明后再自行判断。
- OpenDIYFont 与 Shizuku Next 安装包保留 SHA-256 校验；缓存被修改时会拒绝安装/推送。
- 「启用多字重」只处理 OpenDIYFont 自己创建的主题资源：先核对资源 ID 与 OpenDIYFont 标记，再只改 `fontWeight` 字段；不会碰其它主题。它依赖 HyperOS 4 的主题管理器内部格式，系统更新后可能失效。
- 字体应用的最后一步必须由你在手机上确认；FoldKit 不记录或上传你的数据。
- 页面和 API 只绑定 `127.0.0.1`；写接口检查 `Host`，仅接受本机页面请求。
- 原生壳的 `下载 TTF` 会保存到 `~/Downloads`；文件选择器偶尔不显示刚推入的文件时，等几秒、重新打开选择器，或在选择器右上角搜索完整文件名。
- 苹方字体的版权和上游说明由其作者及 Apple 决定；本仓库只提供加载它的本地工具，不代替你判断是否适合使用。

## 参与贡献

欢迎提交 Issue 和 Pull Request。提交前请先运行 `./setup.sh` 与上面的测试命令；不要在提交或 Issue 里附带 Apple 专有字体、自行提取的字体文件、APK 或真实设备序列号。

## 后续可以做什么

- 增加字体切换历史/一键回滚按钮（目前恢复默认由 OpenDIYFont 负责）。
- 支持更多 OFL 字体包并按需缓存；给 PingFang 做成可选的手动导入向导。
- 做适配更多 HyperOS 版本的组件版本管理。
- 把 Themetool / HyperTheme 的 MTZ 手动导入流程也做成可视化向导（目前只负责把 MTZ 推到手机）。
