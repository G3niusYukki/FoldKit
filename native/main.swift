import AppKit
import WebKit

final class AppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, WKUIDelegate, WKNavigationDelegate, WKDownloadDelegate, WKScriptMessageHandler {
    private var window: NSWindow!
    private var webView: WKWebView!
    private var serverProcess: Process?
    private var serverURL: URL?
    private var projectRoot: URL!
    private var logHandle: FileHandle?
    private var statusText = "正在启动本地服务…"

    // MARK: - Lifecycle

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        projectRoot = resolveProjectRoot()
        guard projectRoot != nil else {
            showFatal("找不到 FoldKit 项目文件夹。请把 FoldKit.app 放在项目根目录后再打开。")
            return
        }
        buildMenu()
        buildWindow()
        launchServerOrAttach()
    }

    func applicationWillTerminate(_ notification: Notification) {
        if let process = serverProcess, process.isRunning {
            process.terminate()
        }
        try? logHandle?.close()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

    func applicationSupportsSecureRestorableState(_ app: NSApplication) -> Bool {
        true
    }

    // MARK: - Project & server

    private func resolveProjectRoot() -> URL? {
        var candidates: [URL] = [Bundle.main.bundleURL.deletingLastPathComponent()]
        let cwd = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
        candidates.append(cwd)
        for candidate in candidates {
            let python = candidate.appendingPathComponent(".venv/bin/python")
            let server = candidate.appendingPathComponent("foldkit/server.py")
            if FileManager.default.isExecutableFile(atPath: python.path) && FileManager.default.fileExists(atPath: server.path) {
                return candidate
            }
        }
        return nil
    }

    private func runtimeFile() -> URL {
        projectRoot.appendingPathComponent("runtime/server.json")
    }

    private func ping(url: URL) -> Bool {
        guard let data = try? Data(contentsOf: url.appendingPathComponent("api/ping")) else {
            return false
        }
        return (try? JSONSerialization.jsonObject(with: data)) is [String: Any]
            && String(data: data, encoding: .utf8)?.contains("\"FoldKit\"") == true
    }

    private func existingServerURL() -> URL? {
        guard let data = try? Data(contentsOf: runtimeFile()),
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let text = object["url"] as? String,
              let url = URL(string: text),
              url.host == "127.0.0.1",
              ping(url: url)
        else {
            return nil
        }
        return url
    }

    private func launchServerOrAttach() {
        if let existing = existingServerURL() {
            load(existing)
            return
        }
        let runtimeDir = projectRoot.appendingPathComponent("runtime")
        try? FileManager.default.createDirectory(at: runtimeDir, withIntermediateDirectories: true)
        let logURL = runtimeDir.appendingPathComponent("launcher.log")
        FileManager.default.createFile(atPath: logURL.path, contents: nil)
        logHandle = try? FileHandle(forWritingTo: logURL)

        let process = Process()
        process.executableURL = projectRoot.appendingPathComponent(".venv/bin/python")
        process.arguments = ["-u", "-m", "foldkit.server", "--no-browser"]
        process.currentDirectoryURL = projectRoot
        if let logHandle { process.standardOutput = logHandle }
        if let logHandle { process.standardError = logHandle }
        process.terminationHandler = { [weak self] proc in
            DispatchQueue.main.async {
                guard let self else { return }
                if self.serverProcess === proc && proc.terminationStatus != 0 {
                    self.showFatal("FoldKit 本地服务已退出（\(proc.terminationStatus)）。\n可以查看项目文件夹里的 runtime/launcher.log。")
                }
            }
        }
        do {
            try process.run()
            serverProcess = process
        } catch {
            showFatal("无法启动本地服务：\(error.localizedDescription)")
            return
        }

        // The small Python service binds 127.0.0.1 and writes its address to
        // runtime/server.json. Poll briefly until it answers, then attach.
        waitForServer(attemptsLeft: 60)
    }

    private func waitForServer(attemptsLeft: Int) {
        if let url = existingServerURL() {
            load(url)
            return
        }
        guard attemptsLeft > 0, !(serverProcess?.isRunning == false) else {
            showFatal("本地服务启动超时。\n请查看 runtime/launcher.log 获取原因。")
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            self?.waitForServer(attemptsLeft: attemptsLeft - 1)
        }
    }

    // MARK: - Window & web view

    private func buildWindow() {
        let frame = NSRect(x: 0, y: 0, width: 1360, height: 880)
        window = NSWindow(contentRect: frame, styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "FoldKit · 小米 18 Fold 体验工坊"
        window.minSize = NSSize(width: 1080, height: 720)
        window.appearance = NSAppearance(named: .darkAqua)
        window.backgroundColor = NSColor(calibratedRed: 0.039, green: 0.047, blue: 0.039, alpha: 1)
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.center()

        let configuration = WKWebViewConfiguration()
        let controller = WKUserContentController()
        controller.add(self, name: "foldkit")
        configuration.userContentController = controller
        configuration.websiteDataStore = .nonPersistent()

        webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.allowsMagnification = true
        if #available(macOS 12.0, *) {
            webView.underPageBackgroundColor = NSColor(calibratedRed: 0.039, green: 0.047, blue: 0.039, alpha: 1)
        }
        webView.translatesAutoresizingMaskIntoConstraints = false
        let container = NSView(frame: frame)
        container.addSubview(webView)
        NSLayoutConstraint.activate([
            webView.leadingAnchor.constraint(equalTo: container.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: container.trailingAnchor),
            webView.topAnchor.constraint(equalTo: container.topAnchor),
            webView.bottomAnchor.constraint(equalTo: container.bottomAnchor),
        ])
        window.contentView = container
        webView.loadHTMLString(loadingPage(), baseURL: nil)
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    private func load(_ url: URL) {
        serverURL = url
        webView.load(URLRequest(url: url))
    }

    private func loadingPage() -> String {
        return """
        <!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <style>
        *{box-sizing:border-box}html,body{height:100%;margin:0}
        body{display:grid;place-items:center;background:#0a0c0a;color:#f2efe6;font-family:-apple-system,"PingFang SC",sans-serif}
        .wrap{text-align:center;max-width:460px;padding:30px}.mark{width:72px;height:72px;margin:0 auto 24px;border-radius:20px;background:#d8f283;display:grid;place-items:center;color:#10150c;font:800 32px/1 -apple-system}
        h1{font-size:26px;margin:0 0 10px;letter-spacing:-.5px}p{color:#a3ab9e;font-size:14px;line-height:1.7;margin:0}
        .bar{height:4px;width:180px;border-radius:9px;background:#1e251c;margin:24px auto 0;overflow:hidden}
        .bar:after{content:"";display:block;width:45%;height:100%;border-radius:9px;background:#d8f283;animation:go 1.2s ease-in-out infinite alternate}
        @keyframes go{from{transform:translateX(-15%)}to{transform:translateX(140%)}}
        </style></head><body><div class="wrap"><div class="mark">F</div><h1>FoldKit 正在准备你的工坊</h1><p>\(statusText)</p><div class="bar"></div></div></body></html>
        """
    }

    private func showFatal(_ message: String) {
        guard let webView else {
            let alert = NSAlert()
            alert.messageText = "FoldKit 无法启动"
            alert.informativeText = message
            alert.runModal()
            return
        }
        let escaped = message
            .replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
            .replacingOccurrences(of: "\n", with: "<br>")
        webView.loadHTMLString("""
        <!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>
        html,body{height:100%;margin:0}body{display:grid;place-items:center;background:#0a0c0a;color:#f2efe6;font-family:-apple-system,"PingFang SC",sans-serif}
        .wrap{max-width:540px;padding:30px;text-align:center}h1{font-size:24px;margin:0 0 14px;color:#ff7659}p{color:#b6bcae;font-size:14px;line-height:1.8;margin:0}
        </style></head><body><div class="wrap"><h1>FoldKit 没有启动成功</h1><p>\(escaped)</p></div></body></html>
        """, baseURL: nil)
    }

    // MARK: - Menu

    private func buildMenu() {
        let mainMenu = NSMenu()

        let appItem = NSMenuItem()
        mainMenu.addItem(appItem)
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "关于 FoldKit", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "隐藏 FoldKit", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        let hideOthers = appMenu.addItem(withTitle: "隐藏其他", action: #selector(NSApplication.hideOtherApplications(_:)), keyEquivalent: "h")
        hideOthers.keyEquivalentModifierMask = [.command, .option]
        appMenu.addItem(withTitle: "全部显示", action: #selector(NSApplication.unhideAllApplications(_:)), keyEquivalent: "")
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "退出 FoldKit", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appItem.submenu = appMenu

        let editItem = NSMenuItem()
        mainMenu.addItem(editItem)
        let editMenu = NSMenu(title: "编辑")
        editMenu.addItem(withTitle: "撤销", action: Selector(("undo:")), keyEquivalent: "z")
        let redo = editMenu.addItem(withTitle: "重做", action: Selector(("redo:")), keyEquivalent: "Z")
        redo.keyEquivalentModifierMask = [.command, .shift]
        editMenu.addItem(.separator())
        editMenu.addItem(withTitle: "剪切", action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        editMenu.addItem(withTitle: "拷贝", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        editMenu.addItem(withTitle: "粘贴", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        editMenu.addItem(withTitle: "全选", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        editItem.submenu = editMenu

        let viewItem = NSMenuItem()
        mainMenu.addItem(viewItem)
        let viewMenu = NSMenu(title: "显示")
        viewMenu.addItem(withTitle: "重新载入", action: #selector(reloadPage(_:)), keyEquivalent: "r")
        viewMenu.addItem(.separator())
        let fullScreen = viewMenu.addItem(withTitle: "进入全屏幕", action: #selector(NSWindow.toggleFullScreen(_:)), keyEquivalent: "f")
        fullScreen.keyEquivalentModifierMask = [.command, .control]
        viewItem.submenu = viewMenu

        let windowItem = NSMenuItem()
        mainMenu.addItem(windowItem)
        let windowMenu = NSMenu(title: "窗口")
        windowMenu.addItem(withTitle: "最小化", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
        windowMenu.addItem(withTitle: "缩放", action: #selector(NSWindow.performZoom(_:)), keyEquivalent: "")
        windowItem.submenu = windowMenu
        NSApp.windowsMenu = windowMenu

        let helpItem = NSMenuItem()
        mainMenu.addItem(helpItem)
        let helpMenu = NSMenu(title: "帮助")
        helpMenu.addItem(withTitle: "在访达中显示项目文件夹", action: #selector(revealProject), keyEquivalent: "")
        helpItem.submenu = helpMenu
        NSApp.helpMenu = helpMenu

        NSApp.mainMenu = mainMenu
    }

    @objc private func reloadPage(_ sender: Any?) {
        if let url = serverURL, !ping(url: url) {
            webView.load(URLRequest(url: url))
        } else {
            webView.reload()
        }
    }

    @objc private func revealProject() {
        NSWorkspace.shared.activateFileViewerSelecting([projectRoot])
    }

    // MARK: - WKScriptMessageHandler

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        if message.name == "foldkit", let command = message.body as? String, command == "quit" {
            NSApp.terminate(nil)
        }
    }

    // MARK: - Navigation

    private func isLocal(_ url: URL) -> Bool {
        guard let host = url.host else { return false }
        return host == "127.0.0.1" || host == "localhost"
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if navigationAction.shouldPerformDownload {
            decisionHandler(.download)
            return
        }
        guard let url = navigationAction.request.url else {
            decisionHandler(.cancel)
            return
        }
        if !isLocal(url) {
            if ["http", "https", "mailto"].contains(url.scheme ?? "") {
                NSWorkspace.shared.open(url)
            }
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if !navigationResponse.canShowMIMEType {
            decisionHandler(.download)
        } else {
            decisionHandler(.allow)
        }
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        showFatal("页面加载失败：\(error.localizedDescription)")
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        showFatal("无法连接本地服务：\(error.localizedDescription)")
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let alert = NSAlert()
        alert.messageText = "FoldKit"
        alert.informativeText = message
        alert.beginSheetModal(for: window) { _ in completionHandler() }
    }

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, !isLocal(url) {
            NSWorkspace.shared.open(url)
        }
        return nil
    }

    // MARK: - Downloads

    private func safeDownloadsURL(for suggestedFilename: String) -> URL {
        let downloads = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
            ?? URL(fileURLWithPath: NSHomeDirectory()).appendingPathComponent("Downloads")
        let fallback = suggestedFilename.isEmpty ? "FoldKit-download" : URL(fileURLWithPath: suggestedFilename).lastPathComponent
        var target = downloads.appendingPathComponent(fallback)
        let stem = target.deletingPathExtension().lastPathComponent
        let suffix = target.pathExtension
        var n = 2
        while FileManager.default.fileExists(atPath: target.path) {
            let name = suffix.isEmpty ? "\(stem) (\(n))" : "\(stem) (\(n)).\(suffix)"
            target = downloads.appendingPathComponent(name)
            n += 1
        }
        return target
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let destination = safeDownloadsURL(for: suggestedFilename)
        // Let WKDownload create the file itself. Pre-creating a zero-byte
        // destination makes WebKit cancel the transfer on some macOS builds.
        completionHandler(destination)
    }

    func downloadDidFinish(_ download: WKDownload) {
        NSApp.requestUserAttention(.informationalRequest)
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        let alert = NSAlert()
        alert.messageText = "下载没有完成"
        let nsError = error as NSError
        alert.informativeText = "\(error.localizedDescription)（\(nsError.domain) \(nsError.code)）"
        alert.beginSheetModal(for: window, completionHandler: nil)
    }
}

let application = NSApplication.shared
let delegate = AppDelegate()
application.delegate = delegate
application.run()
