using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows;
using System.Windows.Input;
using Microsoft.Web.WebView2.Core;
using Microsoft.Win32;

namespace HauDocs;

public partial class MainWindow : Window
{
    private const string Home = "https://hauquanlycongvan.com/";
    private readonly bool smoke = Environment.GetCommandLineArgs().Contains("--smoke-test");
    private bool ready;
    public MainWindow()
    {
        InitializeComponent();
        if (smoke) { WindowStartupLocation = WindowStartupLocation.Manual; Left = -5000; Top = 0; ShowInTaskbar = false; ShowActivated = false; }
        Loaded += async (_, _) => await InitializeBrowser();
        PreviewKeyDown += OnKeyDown;
        Closed += (_, _) => Browser.Dispose();
    }
    private async Task InitializeBrowser()
    {
        try
        {
            var data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "HAUDocs", smoke ? "SmokeProfile" : "WebProfile");
            var options = new CoreWebView2EnvironmentOptions(smoke ? "--remote-debugging-port=9233 --remote-allow-origins=http://localhost:9233" : "");
            var environment = await CoreWebView2Environment.CreateAsync(null, data, options);
            await Browser.EnsureCoreWebView2Async(environment);
            var core = Browser.CoreWebView2;
            core.Settings.AreDevToolsEnabled = smoke;
            core.Settings.AreDefaultContextMenusEnabled = true;
            core.Settings.IsStatusBarEnabled = false;
            core.Settings.IsWebMessageEnabled = false;
            core.PermissionRequested += (_, args) => args.State = CoreWebView2PermissionState.Deny;
            core.ServerCertificateErrorDetected += (_, args) => args.Action = CoreWebView2ServerCertificateErrorAction.Cancel;
            core.NavigationStarting += (_, args) =>
            {
                if (!IsInternal(args.Uri)) { args.Cancel = true; OpenExternal(args.Uri); return; }
                ErrorPanel.Visibility = Visibility.Collapsed;
                LoadStatus.Text = "Đang tải...";
            };
            core.NavigationCompleted += (_, args) =>
            {
                LoadStatus.Text = "";
                if (!args.IsSuccess && args.WebErrorStatus != CoreWebView2WebErrorStatus.OperationCanceled)
                    ShowError("Không kết nối được HAU Docs. Kiểm tra mạng rồi thử lại.");
            };
            core.DOMContentLoaded += (_, _) => LoadStatus.Text = "";
            core.NewWindowRequested += (_, args) =>
            {
                args.Handled = true;
                if (IsInternal(args.Uri)) core.Navigate(args.Uri); else OpenExternal(args.Uri);
            };
            core.DownloadStarting += OnDownload;
            core.ProcessFailed += (_, _) => ShowError("Trình hiển thị đã dừng. Hãy đóng và mở lại HAU Docs.");
            using var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("HauDocs.native.js")!;
            using var reader = new StreamReader(stream);
            await core.AddScriptToExecuteOnDocumentCreatedAsync("window.__hauNativePlatform='windows';\n" + await reader.ReadToEndAsync());
            ready = true;
            core.Navigate(Home);
        }
        catch (WebView2RuntimeNotFoundException) { ShowError("Máy cần Microsoft Edge WebView2 Runtime. Mở hướng dẫn trong thư mục ứng dụng để cài rồi chạy lại."); }
        catch { ShowError("Không khởi động được HAU Docs. Hãy đóng ứng dụng rồi mở lại."); }
    }
    internal static bool IsInternal(string value)
    {
        if (value.StartsWith("blob:https://hauquanlycongvan.com/", StringComparison.Ordinal)) return true;
        return Uri.TryCreate(value, UriKind.Absolute, out var uri) && uri.Scheme == "https" && uri.Host.Equals("hauquanlycongvan.com", StringComparison.OrdinalIgnoreCase) && uri.Port == 443;
    }
    private static void OpenExternal(string value)
    {
        if (!Uri.TryCreate(value, UriKind.Absolute, out var uri) || uri.Scheme is not ("https" or "http" or "mailto")) return;
        try { Process.Start(new ProcessStartInfo(value) { UseShellExecute = true }); } catch { }
    }
    private void OnDownload(object? sender, CoreWebView2DownloadStartingEventArgs args)
    {
        var name = Path.GetFileName(args.ResultFilePath);
        if (string.IsNullOrWhiteSpace(name)) name = "tai-lieu";
        if (smoke)
        {
            var folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "HAUDocs", "SmokeDownloads");
            Directory.CreateDirectory(folder);
            args.ResultFilePath = Path.Combine(folder, name);
        }
        else
        {
            var dialog = new SaveFileDialog { FileName = name, Title = "Lưu tệp", OverwritePrompt = true };
            if (dialog.ShowDialog(this) != true) { args.Cancel = true; return; }
            args.ResultFilePath = dialog.FileName;
        }
        args.Handled = true;
        var download = args.DownloadOperation;
        LoadStatus.Text = "Đang tải tệp...";
        download.BytesReceivedChanged += (_, _) =>
        {
            var total = download.TotalBytesToReceive;
            LoadStatus.Text = total > 0 ? $"Đang tải tệp {(int)(download.BytesReceived * 100.0 / total.Value)}%" : "Đang tải tệp...";
        };
        download.StateChanged += (_, _) =>
        {
            if (download.State == CoreWebView2DownloadState.Completed) LoadStatus.Text = "Đã lưu tệp";
            else if (download.State == CoreWebView2DownloadState.Interrupted) LoadStatus.Text = "Tải tệp bị gián đoạn";
        };
    }
    private void ShowError(string message) { LoadStatus.Text = ""; ErrorText.Text = message; ErrorPanel.Visibility = Visibility.Visible; }
    private void GoBack(object sender, RoutedEventArgs e) { if (ready && Browser.CanGoBack) Browser.GoBack(); }
    private void GoHome(object sender, RoutedEventArgs e) { if (ready) Browser.CoreWebView2.Navigate(Home); }
    private void Reload(object sender, RoutedEventArgs e) { if (ready) Browser.Reload(); }
    private async void Retry(object sender, RoutedEventArgs e) { if (ready) Browser.CoreWebView2.Navigate(Home); else await InitializeBrowser(); }
    private void OnKeyDown(object sender, KeyEventArgs e)
    {
        if (!ready) return;
        if (e.Key == Key.Left && Keyboard.Modifiers == ModifierKeys.Alt && Browser.CanGoBack) { Browser.GoBack(); e.Handled = true; }
        if (e.Key == Key.R && Keyboard.Modifiers == ModifierKeys.Control) { Browser.Reload(); e.Handled = true; }
    }
}
