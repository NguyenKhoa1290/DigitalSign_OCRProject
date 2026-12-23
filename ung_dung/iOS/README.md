# HAU Docs cho iPhone và iPad

Dự án UIKit/WKWebView dùng https://hauquanlycongvan.com/, iOS/iPadOS tối thiểu 16. Mã nguồn đã chuẩn bị trong `HAUDocs.xcodeproj`; chưa build hoặc kiểm thử bằng Xcode vì môi trường hiện tại là Windows. ZIP mã nguồn không phải tệp cài iPhone.

## Build trên máy Mac

1. Mở `HAUDocs.xcodeproj` trong Xcode 16 hoặc mới hơn.
2. Chọn target **HAUDocs**, vào **Signing & Capabilities**, chọn Team của bạn. Bundle ID mặc định `vn.hau.documents`; đổi nếu tài khoản của bạn cần một ID khác.
3. Chọn simulator để thử không ký phân phối, hoặc chọn iPhone đã kết nối để Xcode xử lý ký và provisioning phù hợp với tài khoản.
4. Khi cần phân phối, dùng Product → Archive rồi Organizer → Distribute App theo phương thức được tài khoản hỗ trợ.

Build simulator bằng terminal trên Mac:

```bash
xcodebuild -project HAUDocs.xcodeproj -scheme HAUDocs \
  -configuration Debug -sdk iphonesimulator \
  -derivedDataPath build CODE_SIGNING_ALLOWED=NO build
```

Chọn ảnh/tệp dùng giao diện của WKWebView. PDF được WebKit hiển thị; tải tệp dùng WKDownload rồi mở trình lưu trong Files. Phiên đăng nhập dùng kho dữ liệu mặc định của WKWebView. Liên kết ngoài mở bằng ứng dụng hệ thống; không bỏ qua TLS.

Thông báo chỉ realtime khi app đang hoạt động; chưa có APNs/background push. Cần kiểm tra thực tế các bước chọn nhiều ảnh, tải Word/PDF có tên tiếng Việt, mở PDF blob, đăng nhập lại và thao tác công văn trước khi phân phối iOS.
