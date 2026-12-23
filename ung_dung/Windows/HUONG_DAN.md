# HAU Docs cho Windows

Chạy **HAUDocs.exe** trong thư mục đã giải nén. Giữ các DLL và thư mục đi kèm. Bản này dành cho Windows 10/11 x64 và đã kèm .NET runtime.

App kết nối https://hauquanlycongvan.com/; đăng nhập bằng tài khoản hiện tại. Cần Internet và máy chủ của hệ thống đang chạy.

Muốn tạo shortcut Desktop và Start Menu, mở PowerShell tại thư mục này rồi chạy:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Cai-dat.ps1
```

Ứng dụng được chép vào `%LOCALAPPDATA%\Programs\HAUDocs` cho tài khoản Windows hiện tại, không cần Admin. Phiên đăng nhập lưu riêng tại `%LOCALAPPDATA%\HAUDocs\WebProfile`.

Nếu thiếu trình hiển thị, cài Microsoft Edge WebView2 Runtime từ https://developer.microsoft.com/en-us/microsoft-edge/webview2/ rồi mở lại app.

EXE là bản phân phối cục bộ, chưa ký chứng thư phát hành Windows. Thông báo chỉ realtime khi app đang mở; chưa có push khi app đóng. Nút Tải xuống mở hộp lưu tệp, giữ tên tệp do hệ thống cung cấp.
