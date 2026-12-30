---
name: tien-do
description: Báo tiến độ hiện tại của công việc theo plan (phần trăm xong, đang làm gì, còn gì, số đo, vướng mắc) và giữ file tiến độ <plan>.tien_do.md đúng với thực tế. Dùng khi người dùng hỏi "tiến độ", "tiến độ hiện tại", "đến đâu rồi", "còn bao nhiêu", "được bao nhiêu %", khi một plan vừa được duyệt cần tạo file tiến độ, hoặc khi mở phiên mới để làm tiếp việc dở.
argument-hint: "[tên hoặc đường dẫn plan]"
---

# Tiến độ

## 1. Tìm plan

- Có tham số thì dùng plan đó. Không có thì dùng plan đang làm trong phiên này.
- Phiên mới: tìm trong `plans/`, `plan.md`, `docs/plans/` của dự án, chọn plan có file `*.tien_do.md` mới sửa nhất;
  không có file tiến độ nào thì chọn plan mới sửa nhất.
- Plan này trỏ tới plan chi tiết thì đọc cả hai. Hai plan không liên quan cùng đang dở: báo ngắn cả hai.
- Không có plan: báo theo việc đang làm trong phiên, không tạo file.

## 2. Đối chiếu với thực tế

Đừng chỉ chép lại file tiến độ. Kiểm nhanh, chỉ đọc:

- Kết quả của bước ghi «xong» có tồn tại không (file, hàm, số dòng). `git status` và `git log` nếu là repo.
- Việc chạy nền: tiến trình còn sống không, dòng cuối của log, số đã xử lý trên tổng số.
- Không chạy lại test hay việc nặng chỉ để báo tiến độ; ghi kết quả lần chạy gần nhất và ngày chạy.

Lệch nhau thì tin thực tế, sửa file tiến độ và nói rõ chỗ lệch. Không xác minh được thì ghi «chưa xác minh».

## 3. Tính phần trăm

Phần trăm = số bước xong / tổng số bước trong plan; luôn ghi kèm hai con số, ví dụ «40 % (6/15 bước)». Một bước chỉ
«xong» khi đạt điều kiện «xong khi» của nó; làm dở không tính. Việc chạy hàng loạt thì báo thêm phần trăm riêng của
nó. Chỉ ước lượng thời gian còn lại khi có tốc độ đo được từ log.

## 4. Trả lời

Tối đa khoảng 12 dòng:

- **Tổng:** phần trăm, số bước.
- **Đang làm:** bước nào, tới đâu.
- **Vừa xong:** kèm số đo quan trọng.
- **Còn lại:** các giai đoạn, mỗi giai đoạn một dòng.
- **Vướng / cần bạn quyết:** nếu có.

Hỏi tiến độ không phải là yêu cầu làm tiếp: trả lời xong thì dừng, trừ khi đang có việc đã được duyệt chạy dở.

## 5. Mẫu file `<tên plan>.tien_do.md`

Không ghi dữ liệu thật (họ tên, số tài khoản, nội dung hồ sơ) vào file này.

```md
# Tiến độ: <tên plan>

Plan: [<tên>.md](<tên>.md) · Cập nhật: <ngày giờ>

**Tổng: <x> % (<a>/<b> bước)** · Đang ở: <giai đoạn, bước>

## Các bước

| Giai đoạn | Bước | Trạng thái | Bằng chứng / số đo |
|---|---|---|---|
| GĐ1 | … | xong / đang làm / chưa / vướng | lệnh, file, con số, ngày |

## Đang chạy nền

| Việc | Lệnh | Log | Đã xong / tổng |
|---|---|---|---|

## Vướng và cần quyết

- …

## Quyết định đã chốt

- <ngày>: <quyết định> (vì sao)

## Làm tiếp từ đâu

<Một đến ba câu đủ để một phiên mới bắt đầu ngay.>
```
