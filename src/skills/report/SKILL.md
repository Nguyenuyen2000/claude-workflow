---
name: report
description: Viết báo cáo hoặc tài liệu cho người đọc (kết quả thử nghiệm, tiến độ, thống kê, giải thích cách làm) ra Markdown, Excel hoặc HTML có biểu đồ, mọi con số lấy từ một bộ số liệu. Dùng khi người dùng nói "làm báo cáo", "tổng hợp lại", "tạo file tóm tắt", "vẽ biểu đồ thống kê", "xuất Excel", "gửi sếp". Không dùng cho phần tóm tắt cuối việc trong chat.
argument-hint: "[nội dung, cho ai, định dạng]"
---

# Báo cáo

## 1. Chốt hai điều

- **Ai đọc và để làm gì.** Suy từ yêu cầu; không rõ thì hỏi một câu.
- **Định dạng.** Người dùng nêu thì theo. Không nêu: Markdown để đọc và lưu, Excel khi cần lọc / tra từng dòng, HTML khi cần
  biểu đồ hoặc trình bày.

| Người đọc | Cần gì | Độ dài |
|---|---|---|
| Người dùng | Kết quả, cách làm giải thích dễ hiểu, bước tiếp | Đủ dùng |
| Quản lý | Kết luận, 3 con số chính, rủi ro, việc cần quyết | 1 trang |
| Khách hàng, cơ quan | Kết quả, cách kiểm chứng, giới hạn; văn phong trang trọng | Ngắn |

## 2. Số liệu trước, chữ sau

- Tính số bằng script từ dữ liệu gốc, lưu vào `data/*.csv` trong thư mục báo cáo; mọi định dạng đọc từ đó. Không chép tay,
  không tính nhẩm.
- Mỗi con số có: đơn vị, mẫu số (n), ngày đo, nguồn. Phân biệt số **đo được**, **ước lượng** và **mục tiêu**.
- Số cũ không chạy lại thì ghi ngày đo.
- Lưu ở nơi dự án đang để báo cáo; không có thì `reports/<yyyy-mm-dd>-<tên ngắn>/`. File đã có thì sao lưu trước khi ghi đè.

## 3. Viết

1. Mở đầu 2–3 câu: kết luận.
2. Bằng chứng: bảng hoặc biểu đồ; tiêu đề nói luôn điều rút ra («Hình sự chiếm 41 % số câu», không phải «Biểu đồ 1»).
3. Giới hạn: điều chưa đo, điều chưa chắc.
4. Việc tiếp theo hoặc việc cần quyết.

Bỏ nhật ký các bước đã làm. Thuật ngữ giải thích ở lần đầu. Kết quả xấu ghi như kết quả tốt. Không có dữ liệu thật trong báo cáo, trừ khi người dùng nói rõ nơi lưu và người nhận.

## 4. Theo định dạng

- **Markdown:** bảng tối đa khoảng 7 cột; sơ đồ `mermaid` khi có nhiều bước nối nhau.
- **Excel:** trang «Tổng hợp» (kết luận, số chính) rồi «Chi tiết». Hàng tiêu đề đậm, cố định, có bộ lọc; số để dạng số;
  cột vừa chữ, chữ dài xuống dòng.
- **HTML:** một file mở được khi không có mạng (CSS, JS, SVG nằm trong file). Vẽ biểu đồ thì đọc skill `dataviz` trước. So
  sánh nhóm: cột ngang xếp từ lớn tới nhỏ, trục bắt đầu từ 0, ghi số ngay trên cột.

## 5. Kiểm rồi giao

Đọc lại file đã tạo: tổng khớp, phần trăm cộng đúng, mỗi con số trong chữ có trong `data/`, đường dẫn mở được. HTML thì chụp
màn hình bằng trình duyệt nếu máy có và nhìn xem có tràn hay đè chữ không. Trả lời bằng kết luận chính và đường dẫn file.
