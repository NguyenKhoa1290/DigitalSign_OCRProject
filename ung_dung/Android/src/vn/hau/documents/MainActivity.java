package vn.hau.documents;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Bundle;
import android.os.Build;
import android.os.Message;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.view.WindowInsets;
import android.webkit.CookieManager;
import android.webkit.JsPromptResult;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.SslErrorHandler;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONObject;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final String HOME = "https://hauquanlycongvan.com/";
    private static final String NATIVE_PATH = "/__hau_native/pdf/";
    private static final int CHOOSE_FILE = 201, SAVE_FILE = 202;
    private static final long MAX_BYTES = 100L * 1024 * 1024;
    private WebView web;
    private FrameLayout root;
    private ProgressBar progress;
    private LinearLayout error;
    private ValueCallback<Uri[]> fileCallback;
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private File pendingFile;
    private FileOutputStream pendingOutput;
    private String pendingId, pendingName, pendingMime;
    private long received;
    private boolean choosingSave, destroyed, modernViewport;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(238,246,251));
        // System bars stay outside the content. Modern WebView receives IME
        // insets and resizes only its visual viewport, like Chrome on Android.
        root.setFitsSystemWindows(false);
        setContentView(root);
        PackageInfo provider = WebView.getCurrentWebViewPackage();
        try { modernViewport = Build.VERSION.SDK_INT >= 30 && provider != null && Integer.parseInt(provider.versionName.split("\\.")[0]) >= 139; }
        catch (RuntimeException ignored) { modernViewport = false; }
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        if (modernViewport) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((view, insets) -> {
                int bars = WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout();
                Insets safe = insets.getInsets(bars);
                view.setPadding(safe.left, safe.top, safe.right, safe.bottom);
                // Bars are handled here; IME must reach Chromium unchanged.
                return new WindowInsets.Builder(insets).setInsets(bars, Insets.NONE).build();
            });
        }
        createWebView();
        if (state == null || web.restoreState(state) == null) web.loadUrl(HOME);
    }

    private void createWebView() {
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(-1,-1));
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);
        FrameLayout.LayoutParams bar = new FrameLayout.LayoutParams(-1, dp(3), Gravity.TOP);
        root.addView(progress, bar);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setSupportMultipleWindows(true);
        settings.setBuiltInZoomControls(false);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setUserAgentString(settings.getUserAgentString() + " HAUDocs/1.0.4");
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String url = request.getUrl().toString();
                if (isInternal(url)) return false;
                if (request.isForMainFrame()) openExternal(url);
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (!isTrustedOrigin(uri.toString()) || !uri.getPath().startsWith(NATIVE_PATH)) return null;
                String relative = uri.getPath().substring(NATIVE_PATH.length());
                if (relative.contains("..") || relative.contains("\\") || relative.startsWith("/")) return missingAsset();
                try {
                    String mime = relative.endsWith(".mjs") ? "text/javascript" : relative.endsWith(".html") ? "text/html" : relative.endsWith(".wasm") ? "application/wasm" : relative.endsWith(".ttf") ? "font/ttf" : "application/octet-stream";
                    HashMap<String,String> headers = new HashMap<>();
                    headers.put("X-Content-Type-Options", "nosniff");
                    return new WebResourceResponse(mime, "UTF-8", 200, "OK", headers, getAssets().open("pdf/" + relative));
                } catch (Exception failure) { return missingAsset(); }
            }
            @Override public void onPageStarted(WebView view, String url, android.graphics.Bitmap favicon) {
                progress.setVisibility(View.VISIBLE);
                if (error != null) error.setVisibility(View.GONE);
            }
            @Override public void onPageFinished(WebView view, String url) {
                progress.setVisibility(View.GONE);
                installIntegration(view,url);
                CookieManager.getInstance().flush();
            }
            @Override public void onPageCommitVisible(WebView view, String url) {
                progress.setVisibility(View.GONE);
                installIntegration(view,url);
            }
            private void installIntegration(WebView view,String url) {
                if (!isTrustedOrigin(url)) return;
                try (InputStream input = getAssets().open("native.js"); InputStream viewport = getAssets().open("viewport.js")) {
                    view.evaluateJavascript("window.__hauNativePlatform='android';window.__hauModernViewport=" + modernViewport + ";\n"
                        + new String(readAll(input),StandardCharsets.UTF_8) + "\n" + new String(readAll(viewport),StandardCharsets.UTF_8), null);
                } catch (Exception failure) { toast("Không khởi tạo được chức năng tệp. Hãy mở lại ứng dụng."); }
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError failure) {
                if (request.isForMainFrame()) showError("Không kết nối được HAU Docs. Kiểm tra mạng rồi thử lại.");
            }
            @Override public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError failure) {
                handler.cancel();
                showError("Không xác minh được kết nối an toàn. Kiểm tra ngày giờ của máy và thử lại.");
            }
            @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                root.removeView(view); view.destroy(); web = null;
                showError("Trình hiển thị đã dừng. Bấm Thử lại để mở lại ứng dụng.");
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onProgressChanged(WebView view, int percent) { progress.setProgress(percent); }
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                String[] accepted = params.getAcceptTypes();
                ArrayList<String> mimeTypes = new ArrayList<>();
                if (accepted != null) for (String type : accepted) for (String part : type.split(",")) {
                    part = part.trim();
                    if (part.contains("/") && !part.contains(";")) mimeTypes.add(part);
                    else if (part.equals(".pdf")) mimeTypes.add("application/pdf");
                    else if (part.equals(".docx")) mimeTypes.add("application/vnd.openxmlformats-officedocument.wordprocessingml.document");
                    else if (part.matches("\\.(png|jpe?g|webp)")) mimeTypes.add("image/*");
                }
                if (!mimeTypes.isEmpty()) intent.putExtra(Intent.EXTRA_MIME_TYPES, mimeTypes.toArray(new String[0]));
                intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try { startActivityForResult(intent, CHOOSE_FILE); }
                catch (ActivityNotFoundException failure) { callback.onReceiveValue(null); fileCallback=null; toast("Máy không có trình chọn tệp."); }
                return true;
            }
            @Override public boolean onJsPrompt(WebView view, String url, String message, String defaultValue, JsPromptResult result) {
                if (!message.startsWith("HAU_NATIVE:")) return false;
                if (!isTrustedOrigin(url)) { result.cancel(); return true; }
                try { result.confirm(handleTransfer(new JSONObject(message.substring(11))).toString()); }
                catch (Exception failure) {
                    if (!choosingSave) discardTransfer();
                    JSONObject response = new JSONObject();
                    try { response.put("ok",false).put("error",failure.getMessage() == null ? "Không lưu được tệp." : failure.getMessage()); } catch (Exception ignored) {}
                    result.confirm(response.toString());
                }
                return true;
            }
            @Override public boolean onCreateWindow(WebView view, boolean dialog, boolean gesture, Message result) {
                if (!gesture) return false;
                WebView popup = new WebView(MainActivity.this);
                popup.setWebViewClient(new WebViewClient() {
                    @Override public boolean shouldOverrideUrlLoading(WebView target, WebResourceRequest request) {
                        String url=request.getUrl().toString();
                        if (isTrustedOrigin(url) && web != null) web.loadUrl(url);
                        else if (!url.startsWith("blob:")) openExternal(url);
                        popup.destroy(); return true;
                    }
                });
                ((WebView.WebViewTransport)result.obj).setWebView(popup); result.sendToTarget(); return true;
            }
        });
        web.setDownloadListener((url, userAgent, disposition, mime, length) -> {
            if (isInternal(url)) toast("Hãy dùng nút Tải xuống trong công văn để lưu tệp.");
        });
    }

    private JSONObject handleTransfer(JSONObject value) throws Exception {
        String action=value.optString("action");
        if (action.equals("notice")) { toast(value.optString("message")); return new JSONObject().put("ok",true); }
        if (action.equals("begin")) {
            if (pendingFile != null || choosingSave) throw new Exception("Hãy hoàn tất lưu tệp trước.");
            long size=value.optLong("size");
            if (size < 0 || size > MAX_BYTES) throw new Exception("Tệp vượt quá 100 MB.");
            pendingId=UUID.randomUUID().toString();
            pendingName=safeName(value.optString("filename","tai-lieu"));
            pendingMime=value.optString("mime","application/octet-stream");
            if (!pendingMime.matches("[a-zA-Z0-9!#$&^_.+-]+/[a-zA-Z0-9!#$&^_.+-]+")) pendingMime="application/octet-stream";
            pendingFile=new File(getCacheDir(), "export-"+pendingId);
            pendingOutput=new FileOutputStream(pendingFile); received=0;
            return new JSONObject().put("ok",true).put("id",pendingId);
        }
        if (pendingId == null || !pendingId.equals(value.optString("id")) || choosingSave) throw new Exception("Phiên tải tệp không còn hợp lệ.");
        if (action.equals("chunk")) {
            String encoded=value.optString("data");
            if (encoded.length() > 70000 || pendingOutput == null) throw new Exception("Gói tệp không hợp lệ.");
            byte[] bytes=Base64.decode(encoded,Base64.NO_WRAP);
            received+=bytes.length;
            if (received > MAX_BYTES) throw new Exception("Tệp vượt quá 100 MB.");
            pendingOutput.write(bytes);
        } else if (action.equals("end")) {
            if (received != value.optLong("size",-1)) throw new Exception("Tệp tải xuống chưa đầy đủ.");
            pendingOutput.close(); pendingOutput=null; choosingSave=true;
            Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE); intent.setType(pendingMime); intent.putExtra(Intent.EXTRA_TITLE,pendingName);
            try { startActivityForResult(intent,SAVE_FILE); }
            catch (ActivityNotFoundException failure) { choosingSave=false; discardTransfer(); throw new Exception("Máy không có trình lưu tệp."); }
        } else if (action.equals("cancel")) discardTransfer();
        else throw new Exception("Thao tác không hợp lệ.");
        return new JSONObject().put("ok",true);
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request,result,data);
        if (request == CHOOSE_FILE && fileCallback != null) {
            ArrayList<Uri> chosen=new ArrayList<>();
            if (result == RESULT_OK && data != null) {
                ClipData clips=data.getClipData();
                if (clips != null) for (int i=0; i<clips.getItemCount(); i++) chosen.add(clips.getItemAt(i).getUri());
                else if (data.getData() != null) chosen.add(data.getData());
            }
            fileCallback.onReceiveValue(chosen.isEmpty() ? null : chosen.toArray(new Uri[0])); fileCallback=null;
        }
        if (request == SAVE_FILE) {
            if (result != RESULT_OK || data == null || data.getData() == null || pendingFile == null) { choosingSave=false; discardTransfer(); return; }
            Uri destination=data.getData(); final File source=pendingFile;
            io.execute(() -> {
                boolean success=false;
                try (InputStream input=new java.io.FileInputStream(source); OutputStream output=getContentResolver().openOutputStream(destination,"wt")) {
                    if (output == null) throw new Exception();
                    byte[] buffer=new byte[65536]; int count;
                    while ((count=input.read(buffer)) != -1) output.write(buffer,0,count);
                    output.flush(); success=true;
                } catch (Exception failure) { try { getContentResolver().delete(destination,null,null); } catch (Exception ignored) {} }
                boolean saved=success;
                runOnUiThread(() -> { choosingSave=false; discardTransfer(); toast(saved ? "Đã lưu tệp" : "Không lưu được tệp. Hãy thử lại."); });
            });
        }
    }
    private void discardTransfer() {
        try { if (pendingOutput != null) pendingOutput.close(); } catch (Exception ignored) {}
        if (pendingFile != null) pendingFile.delete();
        pendingOutput=null; pendingFile=null; pendingId=null; received=0;
    }
    private void showError(String message) {
        progress.setVisibility(View.GONE);
        if (error == null) {
            error=new LinearLayout(this); error.setOrientation(LinearLayout.VERTICAL); error.setGravity(Gravity.CENTER); error.setPadding(dp(28),dp(28),dp(28),dp(28)); error.setBackgroundColor(Color.rgb(238,246,251));
            root.addView(error,new FrameLayout.LayoutParams(-1,-1));
        }
        error.removeAllViews(); error.setVisibility(View.VISIBLE);
        TextView label=new TextView(this); label.setText(message); label.setTextSize(18); label.setTextColor(Color.rgb(23,52,73)); label.setGravity(Gravity.CENTER);
        error.addView(label,new LinearLayout.LayoutParams(-1,-2));
        Button retry=new Button(this); retry.setText("Thử lại");
        LinearLayout.LayoutParams spacing=new LinearLayout.LayoutParams(-2,-2); spacing.topMargin=dp(24); error.addView(retry,spacing);
        retry.setOnClickListener(v -> { error.setVisibility(View.GONE); if (web==null) createWebView(); web.loadUrl(HOME); });
    }
    private static boolean isTrustedOrigin(String value) {
        try { Uri uri=Uri.parse(value); return "https".equals(uri.getScheme()) && "hauquanlycongvan.com".equalsIgnoreCase(uri.getHost()) && (uri.getPort()==-1 || uri.getPort()==443); }
        catch (Exception ignored) { return false; }
    }
    private static boolean isInternal(String value) { return isTrustedOrigin(value) || value.startsWith("blob:"+HOME); }
    private static WebResourceResponse missingAsset() {
        return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",new HashMap<String,String>(),new ByteArrayInputStream("Not found".getBytes(StandardCharsets.UTF_8)));
    }
    private void openExternal(String value) {
        Uri uri=Uri.parse(value); String scheme=uri.getScheme();
        if (!"https".equals(scheme) && !"http".equals(scheme) && !"mailto".equals(scheme)) return;
        try { startActivity(new Intent(Intent.ACTION_VIEW,uri)); } catch (ActivityNotFoundException ignored) { toast("Không có ứng dụng mở liên kết này."); }
    }
    private static String safeName(String value) {
        String name=value.replaceAll("[\\\\/\\p{Cntrl}:*?\"<>|]","_").trim();
        if (name.length()>180) name=name.substring(name.length()-180);
        if (name.isEmpty() || name.equals(".") || name.equals("..")) return "tai-lieu";
        return name;
    }
    private static byte[] readAll(InputStream input) throws Exception { java.io.ByteArrayOutputStream bytes=new java.io.ByteArrayOutputStream(); byte[] buffer=new byte[8192]; int count; while((count=input.read(buffer))!=-1) bytes.write(buffer,0,count); return bytes.toByteArray(); }
    private int dp(int value) { return Math.round(value*getResources().getDisplayMetrics().density); }
    private void toast(String message) { if (!destroyed) Toast.makeText(this,message,Toast.LENGTH_LONG).show(); }
    @Override public void onBackPressed() {
        if (web==null) { super.onBackPressed(); return; }
        web.evaluateJavascript("(()=>{const p=document.querySelector('[data-hau-native-preview]');if(p){p.remove();return true}return false})()", value -> {
            if ("true".equals(value)) return;
            if (web!=null && web.canGoBack()) web.goBack(); else MainActivity.super.onBackPressed();
        });
    }
    @Override protected void onSaveInstanceState(Bundle state) { if(web!=null) web.saveState(state); super.onSaveInstanceState(state); }
    @Override protected void onPause() { super.onPause(); CookieManager.getInstance().flush(); }
    @Override protected void onDestroy() {
        destroyed=true;
        if (fileCallback!=null) fileCallback.onReceiveValue(null);
        if (web!=null) { root.removeView(web); web.destroy(); }
        if (!choosingSave) discardTransfer();
        io.shutdown(); super.onDestroy();
    }
}
