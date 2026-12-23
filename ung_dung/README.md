# Ứng dụng HAU Docs

Ứng dụng dùng giao diện, tài khoản và phân quyền hiện tại tại **https://hauquanlycongvan.com/**. Đây là ứng dụng cài trên thiết bị, kết nối hệ thống đang chạy; không chứa backend, khóa ký công văn, API key LLM hoặc dữ liệu công văn. Cần Internet và máy chủ/tunnel hoạt động.

## Bản dùng thử

| Nền tảng | Tệp | Trạng thái |
|---|---|---|
| Android 10 trở lên | [HAUDocs-1.0.4.apk](PhatHanh/Android/HAUDocs-1.0.4.apk) | APK ký bằng khóa phân phối cục bộ; cài trực tiếp hoặc cập nhật bản cũ |
| Windows 10/11 x64 | [HAUDocs-Windows-x64.zip](PhatHanh/Windows/HAUDocs-Windows-x64.zip) | Giải nén rồi chạy HAUDocs.exe; kèm .NET runtime |
| iOS/iPadOS 16 trở lên | [HAUDocs-iOS-source.zip](PhatHanh/iOS/HAUDocs-iOS-source.zip) | Dự án Xcode, chưa có IPA và chưa kiểm thử trên iPhone |

### Android

1. Chép APK sang điện thoại và mở tệp. Cho phép trình đang mở APK cài ứng dụng khi Android yêu cầu.
2. Mở **HAU Docs** và đăng nhập bằng tài khoản đang dùng trên web.
3. Tải ảnh/PDF/Word bằng trình chọn tệp của điện thoại; cho phép chọn nhiều ảnh. Tải xuống mở hộp chọn nơi lưu của Android, giữ tên từ ứng dụng web.

Bản 1.0.4 dùng cơ chế vùng nhìn thấy của Chromium: trên Android 11+ với WebView 139+, bố cục trang giữ nguyên kích thước, phần nhìn thấy thu lại theo bàn phím và tự cuộn đến ô nhập. Đã bỏ adjustPan và lời gọi đẩy trang lặp của bản 1.0.3. Android/WebView cũ dùng nhánh tương thích resize, giữ kích thước khung đăng nhập và cho phép cuộn trên bàn phím. Cài đè bằng cùng khóa ký, không cần gỡ bản cũ.

App không yêu cầu quyền đọc toàn bộ bộ nhớ. Ảnh/tệp được cấp quyền theo lần chọn. Bản PDF xem ngay trong app bằng PDF.js đóng gói sẵn, có chọn trang và thu phóng; không gửi PDF sang dịch vụ xem tài liệu bên ngoài.

Nên dùng Android System WebView/Chrome được cập nhật để hỗ trợ giao diện Blazor và bộ xem PDF. Đã kiểm tra trực tiếp trên Xiaomi 15 Pro, Android 16/WebView 146 qua ADB không dây, dùng trang đăng nhập thật tại tên miền và nội dung gõ thử, không gửi đăng nhập. Đối chiếu bản 1.0.3 tái hiện ô mật khẩu bị che 53 pixel; bản sửa giữ ô nhập trên bàn phím, font và tỷ lệ trang không đổi. Nhánh WebView cũ được kiểm tra trên Android 13/WebView 109 giả lập. Bằng chứng tại `outputs/native-apps/chrome-viewport/`.

### Windows

1. Giải nén ZIP vào một thư mục.
2. Chạy **HAUDocs.exe** trong thư mục đó. Giữ các DLL và thư mục đi kèm; không chép riêng một tệp EXE.
3. Nếu muốn có shortcut Desktop/Start Menu, mở PowerShell tại thư mục đã giải nén và chạy:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Cai-dat.ps1
```

Script cài cho người dùng hiện tại vào `%LOCALAPPDATA%\Programs\HAUDocs`, không cần quyền Admin. Hồ sơ đăng nhập lưu riêng tại `%LOCALAPPDATA%\HAUDocs\WebProfile`.

Máy cần [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/). .NET runtime đã đi kèm bản phát hành. EXE hiện chưa được ký bằng chứng thư phân phối Windows. Mở tệp/PDF và tải xuống dùng WebView2 cùng hộp lưu tệp của Windows.

### iOS

Không có IPA trong thư mục phát hành. Bản được cung cấp là mã nguồn UIKit/WKWebView và dự án Xcode. Chuyển thư mục iOS sang máy Mac, mở `HAUDocs.xcodeproj`, chọn Team trong Signing & Capabilities rồi build cho simulator hoặc iPhone. Xem [hướng dẫn iOS](iOS/README.md).

## Chức năng và giới hạn

- Giao diện sáng/tối, công văn, OCR, ký số và quyền truy cập dùng cùng hệ thống hiện tại. App không tăng quyền cho bất kỳ vai trò nào.
- App dùng HTTPS, không bỏ kiểm tra chứng thư kết nối và không mở HTTP bên trong WebView. Liên kết ngoài chuyển sang trình duyệt/ứng dụng hệ thống.
- Thông báo realtime dùng kết nối đang có của web khi app mở. Chưa tích hợp push notification khi app đóng hoặc bị hệ điều hành dừng.
- Cập nhật giao diện web trên máy chủ sẽ có hiệu lực khi app tải lại. Thay đổi chức năng native cần build và cài bản mới.
- Bộ chuyển tệp Android giới hạn 100 MB cho một lần tải xuống; giới hạn tải lên/OCR vẫn do backend hiện tại quyết định.

## Cấu trúc và build

```text
ung_dung/
  Android/       Mã Java, manifest, tài nguyên và Build.ps1
  Windows/       Dự án WPF/WebView2, Build.ps1 và script tạo shortcut
  iOS/           Dự án Xcode và mã Swift
  Shared/        Tích hợp tệp Android và PDF.js
  PhatHanh/      APK, thư mục EXE/ZIP Windows và ZIP mã nguồn iOS
  .private/      Khóa ký APK cục bộ, không phân phối hoặc đưa lên Git
```

Build Windows bằng .NET SDK 10:

```powershell
.\Windows\Build.ps1
```

Build Android bằng JDK 17, Android platform API 35 và build-tools 34/35:

```powershell
.\Android\Build.ps1 -AndroidJar 'C:\Android\Sdk\platforms\android-35\android.jar' -BuildTools 'C:\Android\Sdk\build-tools\35.0.0'
```

Khóa APK và tệp mật khẩu được tạo cục bộ trong `.private`. Giữ bản sao riêng của cả hai để ký các bản cập nhật cùng ứng dụng; các tệp này không nằm trong bộ phát hành. Khóa này dùng ký gói cài đặt, khác khóa ký số công văn trên máy chủ.

PDF.js được phân phối theo Apache-2.0; phiên bản, giấy phép và tài nguyên đi kèm tại `Shared/pdf`. Nguồn API: [Android WebChromeClient](https://developer.android.com/reference/android/webkit/WebChromeClient), [WebView2 downloads](https://learn.microsoft.com/en-us/microsoft-edge/webview2/how-to/handle-downloads), [Apple WKDownload](https://developer.apple.com/documentation/webkit/wkdownload).

Bằng chứng kiểm tra và ảnh tại `outputs/native-apps` của dự án. Các kiểm tra dùng dữ liệu fixture và trang đăng nhập công khai, không tạo/xóa công văn thật hoặc gọi OCR.
