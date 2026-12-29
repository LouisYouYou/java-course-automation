import AppKit
import Foundation

struct ServerState: Codable {
    let pid: Int32
    let launcherPid: Int32
    let port: Int
    let url: String
    let startedAt: String
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    private var statusItem: NSStatusItem?
    private var statusLineItem: NSMenuItem?
    private var openStudioItem: NSMenuItem?
    private var openPortalItem: NSMenuItem?
    private var syncLocalItem: NSMenuItem?
    private var batchPptxItem: NSMenuItem?

    private var projectDir: URL!
    private var logFileURL: URL!
    private var stateFileURL: URL!
    private var logHandle: FileHandle?

    private var serverProcess: Process?
    private var stdoutPipe: Pipe?
    private var ownedServer = false
    private var isStopping = false
    private var isRestarting = false

    private var activePort: Int = 5588
    private var activeURL: URL {
        URL(string: "http://127.0.0.1:\(activePort)/#automation")!
    }
    private var portalHomeURL: URL {
        URL(string: "http://127.0.0.1:\(activePort)/")!
    }

    private var sigTermSource: DispatchSourceSignal?
    private var sigIntSource: DispatchSourceSignal?

    private let outputLock = NSLock()
    private var detectedPortFromLog: Int?

    private var noBrowserMode: Bool {
        ProcessInfo.processInfo.environment["JCA_NO_BROWSER"] == "1"
    }

    private var preferredPortEnv: Int? {
        if let raw = ProcessInfo.processInfo.environment["JCA_PORT"],
           let p = Int(raw.trimmingCharacters(in: .whitespacesAndNewlines)),
           p > 0 && p < 65536 {
            return p
        }
        return nil
    }

    private lazy var loopbackSession: URLSession = {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 2.0
        cfg.timeoutIntervalForResource = 3.0
        cfg.connectionProxyDictionary = [:]
        return URLSession(configuration: cfg)
    }()

    private lazy var actionSession: URLSession = {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 120.0
        cfg.timeoutIntervalForResource = 180.0
        cfg.connectionProxyDictionary = [:]
        return URLSession(configuration: cfg)
    }()

    func applicationDidFinishLaunching(_ notification: Notification) {
        setupSignalHandlers()

        guard let resolvedDir = resolveProjectDirectory() else {
            showErrorAlert(
                title: "找不到 java-course-automation 專案資料夾",
                message: "請將「JAVA共學趣自動化中心.app」放回專案目錄，或重新執行 packaging/macos/build_macos_app.sh 建置。"
            )
            NSApp.terminate(nil)
            return
        }

        projectDir = resolvedDir
        let logsDir = projectDir.appendingPathComponent("logs", isDirectory: true)
        try? FileManager.default.createDirectory(at: logsDir, withIntermediateDirectories: true)
        logFileURL = logsDir.appendingPathComponent("macos-launcher.log")
        stateFileURL = logsDir.appendingPathComponent("server_state.json")

        if handleAlreadyRunningAppInstance() {
            NSApp.terminate(nil)
            return
        }

        setupMainMenu()
        setupStatusBar()
        startOrAttachServer()
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        if !noBrowserMode {
            openURLInBrowser(activeURL)
        }
        return true
    }

    func applicationDockMenu(_ sender: NSApplication) -> NSMenu? {
        return buildControlMenu(includeQuit: false)
    }

    func applicationWillTerminate(_ notification: Notification) {
        stopOwnedServer()
    }

    // MARK: - Single Instance

    private func handleAlreadyRunningAppInstance() -> Bool {
        guard let bundleId = Bundle.main.bundleIdentifier else { return false }
        let others = NSRunningApplication.runningApplications(withBundleIdentifier: bundleId)
            .filter { $0.processIdentifier != ProcessInfo.processInfo.processIdentifier }
        guard !others.isEmpty else { return false }

        if let state = readServerState(), let url = URL(string: state.url) {
            if !noBrowserMode {
                openURLInBrowser(url)
            }
        } else if !noBrowserMode {
            openURLInBrowser(activeURL)
        }
        return true
    }

    // MARK: - Directory & Python Discovery

    private func hasPortableServer(_ url: URL) -> Bool {
        FileManager.default.fileExists(atPath: url.appendingPathComponent("portable_server.py").path)
    }

    private func resolveProjectDirectory() -> URL? {
        var candidates: [URL] = []

        if let envDir = ProcessInfo.processInfo.environment["JCA_PROJECT_DIR"], !envDir.isEmpty {
            candidates.append(URL(fileURLWithPath: (envDir as NSString).expandingTildeInPath))
        }

        let bundleParent = Bundle.main.bundleURL.deletingLastPathComponent()
        candidates.append(bundleParent)
        candidates.append(bundleParent.deletingLastPathComponent())

        if let plistPath = Bundle.main.object(forInfoDictionaryKey: "JCAProjectPath") as? String, !plistPath.isEmpty {
            candidates.append(URL(fileURLWithPath: (plistPath as NSString).expandingTildeInPath))
        }

        let home = FileManager.default.homeDirectoryForCurrentUser
        candidates.append(home.appendingPathComponent("projects/05-desktop-and-tools/java-course-automation"))
        candidates.append(home.appendingPathComponent("projects/java-course-automation"))
        candidates.append(home.appendingPathComponent("Projects/05-desktop-and-tools/java-course-automation"))
        candidates.append(home.appendingPathComponent("Projects/java-course-automation"))

        for cand in candidates {
            let resolved = cand.resolvingSymlinksInPath()
            if hasPortableServer(resolved) {
                return resolved
            }
        }

        // Interactive fallback if user moved the .app to an unknown path
        let panel = NSOpenPanel()
        panel.title = "請選擇 java-course-automation 專案資料夾"
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        NSApp.activate(ignoringOtherApps: true)
        if panel.runModal() == .OK, let picked = panel.url, hasPortableServer(picked) {
            return picked
        }
        return nil
    }

    private func resolvePythonExecutable() -> String? {
        let fm = FileManager.default
        var candidates: [String] = []

        if let envPy = ProcessInfo.processInfo.environment["JCA_PYTHON"], !envPy.isEmpty {
            candidates.append(envPy)
        }
        candidates.append(projectDir.appendingPathComponent(".venv/bin/python3").path)
        candidates.append(projectDir.appendingPathComponent(".venv/bin/python").path)
        candidates.append("/opt/homebrew/bin/python3")
        candidates.append("/Library/Frameworks/Python.framework/Versions/Current/bin/python3")

        let fwVersions = "/Library/Frameworks/Python.framework/Versions"
        if let versions = try? fm.contentsOfDirectory(atPath: fwVersions) {
            for ver in versions.sorted(by: >) where ver.hasPrefix("3.") {
                candidates.append("\(fwVersions)/\(ver)/bin/python3")
            }
        }
        candidates.append("/usr/local/bin/python3")
        candidates.append("/usr/bin/python3")

        for path in candidates {
            if fm.isExecutableFile(atPath: path) {
                return path
            }
        }
        return nil
    }

    // MARK: - Menu Setup

    private func setupMainMenu() {
        let mainMenu = NSMenu()
        let appMenuItem = NSMenuItem()
        mainMenu.addItem(appMenuItem)

        let appMenu = NSMenu(title: "JAVA共學趣自動化中心")
        appMenu.addItem(withTitle: "開啟自動化中心（瀏覽器）", action: #selector(openStudioAction), keyEquivalent: "o")
        appMenu.addItem(withTitle: "重新啟動伺服器", action: #selector(restartServerAction), keyEquivalent: "r")
        appMenu.addItem(NSMenuItem.separator())
        appMenu.addItem(withTitle: "結束並停止伺服器", action: #selector(quitAction), keyEquivalent: "q")
        appMenuItem.submenu = appMenu

        NSApp.mainMenu = mainMenu
    }

    private func setupStatusBar() {
        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = item.button {
            if let img = NSImage(systemSymbolName: "gearshape.2.fill", accessibilityDescription: "JAVA共學趣自動化中心") {
                img.isTemplate = true
                button.image = img
                button.imagePosition = .imageLeading
                button.title = " JAVA自動化"
            } else {
                button.title = "JAVA自動化"
            }
            button.toolTip = "JAVA共學趣自動化中心"
        }

        item.menu = buildControlMenu(includeQuit: true)
        statusItem = item
    }

    private func buildControlMenu(includeQuit: Bool) -> NSMenu {
        let menu = NSMenu()

        let statusLine = NSMenuItem(title: "● 正在啟動伺服器...", action: nil, keyEquivalent: "")
        statusLine.isEnabled = false
        menu.addItem(statusLine)
        if includeQuit {
            statusLineItem = statusLine
        }

        menu.addItem(NSMenuItem.separator())

        let studioItem = NSMenuItem(title: "開啟自動化中心（瀏覽器）", action: #selector(openStudioAction), keyEquivalent: "o")
        studioItem.target = self
        menu.addItem(studioItem)

        let portalItem = NSMenuItem(title: "開啟 JAVA共學趣首頁", action: #selector(openPortalAction), keyEquivalent: "")
        portalItem.target = self
        menu.addItem(portalItem)

        if includeQuit {
            openStudioItem = studioItem
            openPortalItem = portalItem
        }

        menu.addItem(NSMenuItem.separator())

        let syncItem = NSMenuItem(title: "同步本地課程資料 (sync-local)", action: #selector(syncLocalAction), keyEquivalent: "")
        syncItem.target = self
        menu.addItem(syncItem)

        let pptxItem = NSMenuItem(title: "批次轉換全部 PPTX 教材", action: #selector(batchPptxAction), keyEquivalent: "")
        pptxItem.target = self
        menu.addItem(pptxItem)

        if includeQuit {
            syncLocalItem = syncItem
            batchPptxItem = pptxItem
        }

        menu.addItem(NSMenuItem.separator())

        let logItem = NSMenuItem(title: "檢視執行日誌 (macos-launcher.log)", action: #selector(openLogAction), keyEquivalent: "")
        logItem.target = self
        menu.addItem(logItem)

        let finderItem = NSMenuItem(title: "在 Finder 顯示專案資料夾", action: #selector(revealProjectAction), keyEquivalent: "")
        finderItem.target = self
        menu.addItem(finderItem)

        let restartItem = NSMenuItem(title: "重新啟動伺服器", action: #selector(restartServerAction), keyEquivalent: "r")
        restartItem.target = self
        menu.addItem(restartItem)

        if includeQuit {
            menu.addItem(NSMenuItem.separator())
            let quitItem = NSMenuItem(title: "結束並停止伺服器", action: #selector(quitAction), keyEquivalent: "q")
            quitItem.target = self
            menu.addItem(quitItem)
        }

        return menu
    }

    private func updateStatusText(_ text: String, ready: Bool) {
        DispatchQueue.main.async {
            self.statusLineItem?.title = text
            self.openStudioItem?.isEnabled = ready
            self.openPortalItem?.isEnabled = ready
            self.syncLocalItem?.isEnabled = ready
            self.batchPptxItem?.isEnabled = ready
        }
    }

    // MARK: - Server Lifecycle

    private func startOrAttachServer() {
        // If no explicit port override, check if an existing healthy server is already live
        if preferredPortEnv == nil, let existing = readServerState(), isProcessAlive(existing.pid) {
            checkHealth(port: existing.port) { [weak self] healthy, reportedPid in
                guard let self = self else { return }
                if healthy && (reportedPid == nil || reportedPid == existing.pid) {
                    self.activePort = existing.port
                    self.ownedServer = false
                    self.updateStatusText("● 已連線現有伺服器 (127.0.0.1:\(existing.port))", ready: true)
                    if !self.noBrowserMode {
                        DispatchQueue.main.async {
                            self.openURLInBrowser(self.activeURL)
                        }
                    }
                } else {
                    self.launchManagedServer()
                }
            }
            return
        }
        launchManagedServer()
    }

    private func launchManagedServer() {
        guard let pythonPath = resolvePythonExecutable() else {
            showErrorAlert(
                title: "找不到可用的 Python 3 執行環境",
                message: "請先安裝 Python 3（例如 brew install python），或在專案中建立 .venv 後重試。"
            )
            NSApp.terminate(nil)
            return
        }

        isStopping = false
        outputLock.lock()
        detectedPortFromLog = preferredPortEnv
        outputLock.unlock()

        if let p = preferredPortEnv {
            activePort = p
        } else {
            activePort = 5588
        }

        updateStatusText("● 正在啟動伺服器...", ready: false)

        // Prepare fresh log file
        let header = "=== JAVA共學趣自動化中心 macOS 啟動器 (\(ISO8601DateFormatter().string(from: Date()))) ===\nProject: \(projectDir.path)\nPython : \(pythonPath)\n\n"
        try? header.data(using: .utf8)?.write(to: logFileURL, options: .atomic)
        logHandle = try? FileHandle(forWritingTo: logFileURL)
        logHandle?.seekToEndOfFile()

        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: pythonPath)
        var args = ["-u", projectDir.appendingPathComponent("portable_server.py").path, "--no-browser"]
        if let p = preferredPortEnv {
            args.append("--port=\(p)")
        }
        proc.arguments = args
        proc.currentDirectoryURL = projectDir

        var env = ProcessInfo.processInfo.environment
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["NO_BROWSER"] = "1"
        let defaultPath = "/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        env["PATH"] = (env["PATH"].map { "\($0):\(defaultPath)" }) ?? defaultPath
        proc.environment = env

        let pipe = Pipe()
        proc.standardOutput = pipe
        proc.standardError = pipe
        stdoutPipe = pipe

        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty, let self = self else { return }
            self.appendLog(data)
            if let text = String(data: data, encoding: .utf8) {
                self.parsePortFromOutput(text)
            }
        }

        proc.terminationHandler = { [weak self] finished in
            guard let self = self else { return }
            pipe.fileHandleForReading.readabilityHandler = nil
            try? self.logHandle?.close()
            self.logHandle = nil

            if !self.isStopping && !self.isRestarting {
                self.removeServerStateIfOwned()
                self.updateStatusText("● 伺服器意外停止 (code \(finished.terminationStatus))", ready: false)
                DispatchQueue.main.async {
                    self.showCrashAlert(exitCode: finished.terminationStatus)
                }
            }
        }

        do {
            try proc.run()
        } catch {
            showErrorAlert(
                title: "無法啟動 portable_server.py",
                message: "執行 Python 時發生錯誤：\n\(error.localizedDescription)"
            )
            NSApp.terminate(nil)
            return
        }

        serverProcess = proc
        ownedServer = true

        waitForServerReady(process: proc, deadline: Date().addingTimeInterval(15.0))
    }

    private func parsePortFromOutput(_ text: String) {
        guard let regex = try? NSRegularExpression(pattern: #"http://127\.0\.0\.1:(\d+)"#) else { return }
        let ns = text as NSString
        let matches = regex.matches(in: text, range: NSRange(location: 0, length: ns.length))
        if let m = matches.first, m.numberOfRanges > 1 {
            let portStr = ns.substring(with: m.range(at: 1))
            if let port = Int(portStr) {
                outputLock.lock()
                detectedPortFromLog = port
                outputLock.unlock()
            }
        }
    }

    private func waitForServerReady(process: Process, deadline: Date) {
        if isStopping { return }

        if !process.isRunning {
            return
        }

        outputLock.lock()
        let probePort = detectedPortFromLog ?? activePort
        outputLock.unlock()

        checkHealth(port: probePort) { [weak self] healthy, reportedPid in
            guard let self = self else { return }
            if self.isStopping { return }

            if healthy && (reportedPid == nil || reportedPid == process.processIdentifier) {
                self.activePort = probePort
                self.writeServerState(ServerState(
                    pid: process.processIdentifier,
                    launcherPid: ProcessInfo.processInfo.processIdentifier,
                    port: probePort,
                    url: self.activeURL.absoluteString,
                    startedAt: ISO8601DateFormatter().string(from: Date())
                ))
                self.updateStatusText("● 伺服器運行中 (127.0.0.1:\(probePort))", ready: true)
                if !self.noBrowserMode {
                    DispatchQueue.main.async {
                        self.openURLInBrowser(self.activeURL)
                    }
                }
                return
            }

            if Date() >= deadline {
                self.updateStatusText("● 伺服器啟動逾時", ready: false)
                DispatchQueue.main.async {
                    self.showCrashAlert(exitCode: -1)
                }
                return
            }

            DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: .now() + 0.15) {
                self.waitForServerReady(process: process, deadline: deadline)
            }
        }
    }

    private func checkHealth(port: Int, completion: @escaping (Bool, Int32?) -> Void) {
        guard let url = URL(string: "http://127.0.0.1:\(port)/api/automation/health") else {
            completion(false, nil)
            return
        }
        var req = URLRequest(url: url)
        req.httpMethod = "GET"
        req.cachePolicy = .reloadIgnoringLocalAndRemoteCacheData

        let task = loopbackSession.dataTask(with: req) { data, resp, err in
            guard err == nil,
                  let http = resp as? HTTPURLResponse,
                  http.statusCode == 200,
                  let data = data,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  (obj["ok"] as? Bool) == true else {
                completion(false, nil)
                return
            }
            let pidNum = (obj["pid"] as? NSNumber)?.int32Value
            completion(true, pidNum)
        }
        task.resume()
    }

    private func stopOwnedServer() {
        isStopping = true
        guard ownedServer, let proc = serverProcess else {
            return
        }

        stdoutPipe?.fileHandleForReading.readabilityHandler = nil
        if proc.isRunning {
            proc.terminate()
            let waitDeadline = Date().addingTimeInterval(2.5)
            while proc.isRunning && Date() < waitDeadline {
                Thread.sleep(forTimeInterval: 0.05)
            }
            if proc.isRunning {
                kill(proc.processIdentifier, SIGKILL)
            }
        }
        try? logHandle?.close()
        logHandle = nil
        serverProcess = nil
        ownedServer = false
        removeServerStateIfOwned()
    }

    // MARK: - Actions

    @objc private func openStudioAction() {
        openURLInBrowser(activeURL)
    }

    @objc private func openPortalAction() {
        openURLInBrowser(portalHomeURL)
    }

    @objc private func syncLocalAction() {
        postAutomationAction(
            endpoint: "/api/automation/sync-local",
            body: [:],
            title: "同步本地課程資料"
        ) { json in
            let days = json["dayCount"] as? Int ?? 0
            let ex = json["updatedExamples"] as? Int ?? 0
            let res = json["addedResources"] as? Int ?? 0
            return "已完成本機掃描與索引同步。\n目前課程天數：\(days) 天\n更新範例：\(ex) 支\n新增資源：\(res) 項"
        }
    }

    @objc private func batchPptxAction() {
        postAutomationAction(
            endpoint: "/api/automation/parse-all-pptx",
            body: ["addToCourse": true],
            title: "批次轉換全部 PPTX"
        ) { json in
            let recs = (json["records"] as? [[String: Any]])?.count ?? 0
            let errs = (json["errors"] as? [[String: Any]])?.count ?? 0
            return "批次轉換完成！\n成功產生：\(recs) 份心智圖教學頁\n失敗：\(errs) 份"
        }
    }

    private func postAutomationAction(
        endpoint: String,
        body: [String: Any],
        title: String,
        formatSuccess: @escaping ([String: Any]) -> String
    ) {
        guard let url = URL(string: "http://127.0.0.1:\(activePort)\(endpoint)") else { return }
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: body)

        updateStatusText("● 執行中：\(title)...", ready: false)
        let task = actionSession.dataTask(with: req) { [weak self] data, resp, err in
            guard let self = self else { return }
            self.updateStatusText("● 伺服器運行中 (127.0.0.1:\(self.activePort))", ready: true)

            DispatchQueue.main.async {
                if let err = err {
                    self.showErrorAlert(title: "\(title) 失敗", message: err.localizedDescription)
                    return
                }
                guard let data = data,
                      let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                      (obj["ok"] as? Bool) == true else {
                    let msg = (data.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] })?["error"] as? String
                        ?? "伺服器回應錯誤（HTTP \((resp as? HTTPURLResponse)?.statusCode ?? 0)）"
                    self.showErrorAlert(title: "\(title) 失敗", message: msg)
                    return
                }
                let alert = NSAlert()
                alert.alertStyle = .informational
                alert.messageText = "\(title) 完成"
                alert.informativeText = formatSuccess(obj)
                alert.addButton(withTitle: "開啟自動化中心")
                alert.addButton(withTitle: "關閉")
                NSApp.activate(ignoringOtherApps: true)
                if alert.runModal() == .alertFirstButtonReturn {
                    self.openURLInBrowser(self.activeURL)
                }
            }
        }
        task.resume()
    }

    @objc private func openLogAction() {
        NSWorkspace.shared.open(logFileURL)
    }

    @objc private func revealProjectAction() {
        NSWorkspace.shared.activateFileViewerSelecting([projectDir])
    }

    @objc private func restartServerAction() {
        isRestarting = true
        stopOwnedServer()
        isRestarting = false
        launchManagedServer()
    }

    @objc private func quitAction() {
        stopOwnedServer()
        NSApp.terminate(nil)
    }

    // MARK: - Helpers

    private func openURLInBrowser(_ url: URL) {
        NSWorkspace.shared.open(url)
    }

    private func appendLog(_ data: Data) {
        outputLock.lock()
        defer { outputLock.unlock() }
        logHandle?.write(data)
    }

    private func readServerState() -> ServerState? {
        guard let data = try? Data(contentsOf: stateFileURL) else { return nil }
        return try? JSONDecoder().decode(ServerState.self, from: data)
    }

    private func writeServerState(_ state: ServerState) {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        if let data = try? encoder.encode(state) {
            try? data.write(to: stateFileURL, options: .atomic)
        }
    }

    private func removeServerStateIfOwned() {
        if let state = readServerState(),
           state.launcherPid == ProcessInfo.processInfo.processIdentifier {
            try? FileManager.default.removeItem(at: stateFileURL)
        }
    }

    private func isProcessAlive(_ pid: Int32) -> Bool {
        if pid <= 0 { return false }
        return kill(pid, 0) == 0 || errno == EPERM
    }

    private func setupSignalHandlers() {
        signal(SIGTERM, SIG_IGN)
        signal(SIGINT, SIG_IGN)

        let termSrc = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
        termSrc.setEventHandler { [weak self] in
            self?.quitAction()
        }
        termSrc.resume()
        sigTermSource = termSrc

        let intSrc = DispatchSource.makeSignalSource(signal: SIGINT, queue: .main)
        intSrc.setEventHandler { [weak self] in
            self?.quitAction()
        }
        intSrc.resume()
        sigIntSource = intSrc
    }

    private func showErrorAlert(title: String, message: String) {
        let alert = NSAlert()
        alert.alertStyle = .critical
        alert.messageText = title
        alert.informativeText = message
        alert.addButton(withTitle: "確定")
        NSApp.activate(ignoringOtherApps: true)
        alert.runModal()
    }

    private func showCrashAlert(exitCode: Int32) {
        let tail: String
        if let raw = try? String(contentsOf: logFileURL, encoding: .utf8) {
            let lines = raw.components(separatedBy: .newlines).suffix(14)
            tail = lines.joined(separator: "\n")
        } else {
            tail = "無法讀取執行日誌。"
        }
        let alert = NSAlert()
        alert.alertStyle = .warning
        alert.messageText = exitCode == -1 ? "自動化伺服器啟動逾時" : "自動化伺服器已意外停止 (exit \(exitCode))"
        alert.informativeText = tail
        alert.addButton(withTitle: "檢視日誌")
        alert.addButton(withTitle: "重新啟動")
        alert.addButton(withTitle: "結束")
        NSApp.activate(ignoringOtherApps: true)
        let resp = alert.runModal()
        if resp == .alertFirstButtonReturn {
            openLogAction()
        } else if resp == .alertSecondButtonReturn {
            restartServerAction()
        } else {
            quitAction()
        }
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
