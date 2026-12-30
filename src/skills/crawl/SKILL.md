---
name: crawl
description: Tải dữ liệu từ các nguồn web đã chọn một cách an toàn - thử nhỏ trước, lưu bản gốc và nguồn, đứt thì chạy tiếp được, đối chiếu số lượng. Dùng khi người dùng nói "crawl", "tải dữ liệu từ trang", "tải các văn bản", "lấy thêm câu hỏi từ trang này", hoặc cần sửa / chạy tiếp một lượt crawl. Chưa biết lấy ở trang nào thì dùng web-source-search trước.
argument-hint: "[trang hoặc loại dữ liệu cần tải]"
---

# Crawl dữ liệu

## 1. Trước khi tải

- Đọc README, cấu hình và công cụ tải có sẵn của dự án (ví dụ một module `http.py` lo giãn cách và cache) và **mở rộng nó**,
  không viết crawler mới bên cạnh.
- Chốt với người dùng: trường cần lấy, phạm vi (thời gian, lĩnh vực), khoảng bao nhiêu mục là đủ.
- Được phép không: chỉ trang công khai, theo `robots.txt` và điều khoản. Không vượt CAPTCHA, tường chặn hay đăng nhập,
  không tắt kiểm tra chứng chỉ TLS. Trang thương mại có bản quyền: dừng và hỏi.
- User agent là tên chung của công cụ, không chứa tên hay email người dùng.

## 2. Tìm cách lấy đơn giản nhất

API JSON mà trang tự gọi → sitemap / RSS → HTML → trình duyệt tự động (chỉ khi trang cần JavaScript). Nói cho người dùng
biết đã chọn cách nào và vì sao.

## 3. Thử 10–20 mục

Tải mẫu từ đầu, giữa và cuối danh sách. So bản tách với trang gốc: thiếu đoạn, lẫn menu, sai dấu, câu hỏi dính vào đáp
án, bảng vỡ. Cho người dùng xem vài mục và số ước tính (tổng số mục, dung lượng, thời gian theo tốc độ vừa đo), rồi chờ
đồng ý mới chạy hết.

## 4. Chạy hết

- Lưu **bản gốc** trước, tách sau: sửa cách tách thì không phải tải lại.
- Mỗi mục ghi: URL, ngày tải, mã HTTP, tên file gốc. Khoá chống trùng theo URL hoặc mã của trang.
- Chạy tiếp được: mục đã xong thì bỏ qua; ghi ra file tạm rồi mới đổi tên.
- Giãn cách tối thiểu khoảng 1,5 giây mỗi trang web; gặp 429 / 503 thì chờ lâu dần; lỗi liên tiếp nhiều thì dừng và báo.
- Trang trả mã 200 nhưng nội dung là trang lỗi hay CAPTCHA thì tính là lỗi.
- Chạy nền, log ra file; ghi lệnh, log và số đã tải / tổng vào file tiến độ.

## 5. Sau khi tải

Đối chiếu: số trên trang = tải được + trùng + lỗi + bỏ có lý do. Tải lại phần lỗi một lần. Ẩn tên và thông tin cá nhân
của người hỏi. Rồi chạy skill `kiem-du-lieu`; tách bằng LLM thì theo skill `llm-extraction-prompt`.

Dữ liệu mới để ở file riêng. Chỉ gộp vào bộ chính khi người dùng đồng ý, sau khi sao lưu.
