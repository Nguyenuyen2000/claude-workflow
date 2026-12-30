---
name: kiem-du-lieu
description: Kiểm chất lượng một file dữ liệu Excel, CSV hoặc JSONL (ô trống, dòng trùng, số thứ tự, chữ bị cắt hay lỗi font, câu thiếu câu hỏi hoặc căn cứ, lộ thông tin cá nhân), và lọc, sửa an toàn có sao lưu. Dùng khi người dùng nói "check lại file", "bỏ những câu không có căn cứ", "lọc dữ liệu", "đánh lại số thứ tự", "thống kê theo lĩnh vực", "có câu nào bị thiếu không".
argument-hint: "[đường dẫn file]"
---

# Kiểm dữ liệu

## 1. Kiểm bằng script (chỉ đọc)

```bash
python3 ~/.claude/skills/kiem-du-lieu/scripts/kiem.py FILE --bat-buoc "Câu hỏi,Căn cứ" --khoa "Câu hỏi" --stt STT --nhom "Lĩnh vực"
```

File Excel cần `openpyxl`: dùng Python trong `.venv` của dự án nếu Python hệ thống không có. Chạy không tham số cột trước
để xem tên cột. Script chỉ in số đếm và số dòng; thêm `--mau 10` để in dòng mẫu, không dùng với dữ liệu thật.

## 2. Đọc mắt một mẫu

Script không thấy lỗi về nghĩa. Đọc 20 dòng ngẫu nhiên, cộng vài dòng ngắn nhất, dài nhất. Với bộ hỏi–đáp tìm:

- câu hỏi chỉ còn một phần, hoặc phần diễn biến nằm lẫn trong đáp án;
- đáp án trả lời câu khác, bị cụt, hoặc chỉ là «xem tại…»;
- căn cứ không có trong đáp án, sai số hiệu, hoặc văn bản chưa có hiệu lực vào ngày hỏi;
- hai câu cùng ý chỉ khác vài chữ.

Ước lượng tỷ lệ lỗi từ mẫu và ghi rõ là ước lượng: «3/20 câu trong mẫu».

## 3. Sửa hoặc lọc

1. Báo trước sẽ bỏ hay sửa **bao nhiêu dòng, theo quy tắc nào**, kèm vài ví dụ. Người dùng đã nói rõ quy tắc thì làm
   luôn; quy tắc mơ hồ («câu không hay») thì hỏi.
2. Sao lưu: `<tên>.bak-<ngày giờ>.<đuôi>` cạnh file gốc.
3. Làm bằng script. Giữ nguyên văn chữ gốc trừ khi được yêu cầu sửa; giữ định dạng, độ rộng cột của Excel. Dòng bị bỏ ghi
   ra file riêng kèm lý do, không mất hẳn.
4. Đánh lại số thứ tự **sau cùng**. File khác đang trỏ theo số thứ tự cũ thì nói trước khi đánh lại.
5. Chạy lại script với `--truoc <bản sao lưu>`: số dòng trước − bỏ + thêm phải bằng số dòng sau.

## 4. Báo

Số dòng trước và sau, bỏ bao nhiêu theo từng lý do, đường dẫn file mới, bản sao lưu và file dòng bị bỏ. Thống kê nhóm
xếp từ nhiều tới ít, kèm phần trăm và tổng. Nói rõ phần nào kiểm cả file, phần nào chỉ kiểm trên mẫu.
