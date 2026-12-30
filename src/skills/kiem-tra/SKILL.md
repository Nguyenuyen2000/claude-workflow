---
name: kiem-tra
description: Chạy các lệnh kiểm tra mà dự án có sẵn (lint, kiểu dữ liệu, test, build) theo vùng vừa sửa và báo bằng chứng thật. Dùng trước khi báo xong một việc sửa code, hoặc khi người dùng nói "kiểm tra lại", "chạy test", "verify", "code chạy đúng chưa". Không dùng cho file dữ liệu (dùng kiem-du-lieu) hay chấm điểm AI (dùng danh-gia-rag).
argument-hint: "[phạm vi, để trống = phần vừa sửa]"
---

# Kiểm tra code

## 1. Chọn lệnh

- Theo thứ tự: `CLAUDE.md` / `AGENTS.md` của dự án → `Makefile`, `package.json`, `pyproject.toml` → CI → README.
  Không tự bịa lệnh. Dự án không có test thì nói vậy và kiểm bằng cách chạy thử trên mẫu nhỏ.
- `git status` và `git diff --stat` để biết vùng bị chạm, rồi chọn mức kiểm mà dự án yêu cầu cho vùng đó.
- Test cần cổng, database, container, GPU: xem của ai trước. Máy dùng chung thì không đụng đồ của người khác.

## 2. Chạy

- Test sát chỗ sửa trước, rồi tới mức dự án yêu cầu. Phần độc lập thì chạy song song; phần chung database, cổng hay thư
  mục tạm thì chạy lần lượt. Việc lâu chạy nền, ghi log ra file.
- Giữ mã thoát thật: `lệnh > log 2>&1; echo "exit=$?"`. Đừng để `| tail` hay `| grep` che mất lỗi.
- Test đang chạy thì không sửa code.

## 3. Khi có lỗi: phân loại trước khi sửa

| Loại | Cách nhận ra | Làm gì |
|---|---|---|
| Do thay đổi vừa rồi | Lỗi ở vùng bị chạm; code trước khi sửa không lỗi | Tìm nguyên nhân gốc rồi sửa |
| Có từ trước | Code trước khi sửa cũng lỗi | Báo, không sửa kèm |
| Do môi trường | Thiếu chương trình, quyền, cổng, dữ liệu | Báo cần gì; chạy phần còn lại |
| Chập chờn | Chạy riêng lại thì đạt | Báo cả hai lần chạy, không coi như đạt ngay |

Đọc nguyên nhân trong log, không đoán theo tên test. Kiểm code cũ bằng bản sao ở thư mục tạm, không `stash` hay
`checkout` đè lên thay đổi của người dùng. Không xoá, bỏ qua hay nới test cho xanh.

## 4. Báo cáo

Câu đầu: đạt hay chưa, và lỗi có do thay đổi này không. Sau đó một bảng: nhóm kiểm, lệnh, số đạt / lỗi / bỏ qua. Cuối
cùng: phần **chưa chạy** kèm lý do. Số lỗi theo từng nguyên nhân phải cộng lại đúng tổng. Cập nhật file tiến độ nếu có.
