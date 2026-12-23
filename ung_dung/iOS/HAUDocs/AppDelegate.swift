import UIKit
import WebKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let window = UIWindow(frame: UIScreen.main.bounds)
        window.rootViewController = MainViewController()
        window.makeKeyAndVisible()
        self.window = window
        return true
    }
}

final class MainViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate, UIDocumentPickerDelegate {
    private let home = URL(string: "https://hauquanlycongvan.com/")!
    private var web: WKWebView!
    private var progress = UIProgressView(progressViewStyle: .bar)
    private var observation: NSKeyValueObservation?
    private var errorLabel = UILabel()
    private var errorPanel = UIStackView()
    private var downloads: [ObjectIdentifier: URL] = [:]
    private var exports: [URL] = []
    private var exporting: URL?

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.09, green: 0.20, blue: 0.29, alpha: 1)
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .default()
        let script = WKUserScript(source: "window.__hauNativePlatform='ios';", injectionTime: .atDocumentStart, forMainFrameOnly: true)
        config.userContentController.addUserScript(script)
        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.allowsBackForwardNavigationGestures = true
        web.isOpaque = false
        web.backgroundColor = .systemBackground
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        progress.translatesAutoresizingMaskIntoConstraints = false
        progress.progressTintColor = .systemBlue
        view.addSubview(progress)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            web.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor), web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            progress.topAnchor.constraint(equalTo: web.topAnchor), progress.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            progress.trailingAnchor.constraint(equalTo: view.trailingAnchor)
        ])
        errorPanel.axis = .vertical; errorPanel.spacing = 24; errorPanel.alignment = .center
        errorPanel.backgroundColor = .systemBackground
        errorPanel.isLayoutMarginsRelativeArrangement = true
        errorPanel.layoutMargins = UIEdgeInsets(top: 32, left: 28, bottom: 32, right: 28)
        errorLabel.numberOfLines = 0; errorLabel.textAlignment = .center; errorLabel.font = .systemFont(ofSize: 18)
        let retry = UIButton(type: .system)
        retry.setTitle("Thử lại", for: .normal)
        retry.addTarget(self, action: #selector(reloadHome), for: .touchUpInside)
        errorPanel.addArrangedSubview(errorLabel); errorPanel.addArrangedSubview(retry)
        errorPanel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(errorPanel)
        NSLayoutConstraint.activate([
            errorPanel.centerYAnchor.constraint(equalTo: view.centerYAnchor), errorPanel.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            errorPanel.trailingAnchor.constraint(equalTo: view.trailingAnchor)
        ])
        errorPanel.isHidden = true
        observation = web.observe(\.estimatedProgress, options: .new) { [weak self] web, _ in
            self?.progress.progress = Float(web.estimatedProgress)
            self?.progress.isHidden = web.estimatedProgress >= 1
        }
        reloadHome()
    }
    @objc private func reloadHome() { errorPanel.isHidden = true; web.load(URLRequest(url: home)) }
    private func isInternal(_ url: URL) -> Bool {
        if url.absoluteString.hasPrefix("blob:https://hauquanlycongvan.com/") { return true }
        return url.scheme == "https" && url.host?.lowercased() == home.host && (url.port == nil || url.port == 443)
    }
    private func external(_ url: URL) {
        guard ["https", "http", "mailto"].contains(url.scheme?.lowercased() ?? "") else { return }
        UIApplication.shared.open(url)
    }
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { decisionHandler(.cancel); return }
        guard isInternal(url) else { decisionHandler(.cancel); if action.targetFrame?.isMainFrame != false { external(url) }; return }
        if action.shouldPerformDownload { decisionHandler(.download) } else { decisionHandler(.allow) }
    }
    func webView(_ webView: WKWebView, decidePolicyFor response: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(response.canShowMIMEType ? .allow : .download)
    }
    func webView(_ webView: WKWebView, createWebViewWith config: WKWebViewConfiguration, for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        guard let url = action.request.url else { return nil }
        if isInternal(url) { web.load(action.request) } else { external(url) }
        return nil
    }
    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) { download.delegate = self }
    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) { download.delegate = self }
    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        do {
            let directory = FileManager.default.temporaryDirectory.appendingPathComponent("HAUDocs-" + UUID().uuidString)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            let name = (suggestedFilename as NSString).lastPathComponent
            let url = directory.appendingPathComponent(name.isEmpty ? "tai-lieu" : name)
            downloads[ObjectIdentifier(download)] = url
            completionHandler(url)
        } catch { completionHandler(nil); showError("Không chuẩn bị được tệp tải xuống.") }
    }
    func downloadDidFinish(_ download: WKDownload) {
        guard let url = downloads.removeValue(forKey: ObjectIdentifier(download)) else { return }
        exports.append(url); exportNext()
    }
    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        if let url = downloads.removeValue(forKey: ObjectIdentifier(download)) { try? FileManager.default.removeItem(at: url.deletingLastPathComponent()) }
        showError("Tải tệp bị gián đoạn. Hãy thử lại.")
    }
    private func exportNext() {
        guard exporting == nil, !exports.isEmpty, presentedViewController == nil else { return }
        let url = exports.removeFirst(); exporting = url
        let picker = UIDocumentPickerViewController(forExporting: [url], asCopy: true)
        picker.delegate = self; present(picker, animated: true)
    }
    private func cleanupExport() {
        if let url = exporting { try? FileManager.default.removeItem(at: url.deletingLastPathComponent()) }
        exporting = nil
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in self?.exportNext() }
    }
    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) { cleanupExport() }
    func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) { cleanupExport() }
    private func showError(_ message: String) { errorLabel.text = message; errorPanel.isHidden = false; progress.isHidden = true }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        if (error as NSError).code != NSURLErrorCancelled { showError("Không kết nối được HAU Docs. Kiểm tra mạng rồi thử lại.") }
    }
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        if (error as NSError).code != NSURLErrorCancelled { showError("Không mở được trang. Hãy thử lại.") }
    }
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }
}
