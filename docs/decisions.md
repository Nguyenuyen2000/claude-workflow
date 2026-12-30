# Quyết định thiết kế

Ghi lại lựa chọn và lý do, để sau này sửa workflow không làm hỏng ý định ban đầu. Đổi quyết định thì sửa ngay dòng đó.

| Chủ đề | Quyết định | Vì sao |
|---|---|---|
| Giải thích | Thuật ngữ mới kèm một câu giải thích và ví dụ | Tôi đang học |
| Nơi cài | Phần chung ở `~/.claude`, phần riêng ở từng dự án | Quy tắc chung chỉ sửa một chỗ; dự án vẫn có luật riêng |
| Loại việc | Sửa code, dữ liệu, đánh giá RAG, báo cáo | Bốn loại việc tôi làm nhiều nhất, mỗi loại có lệnh riêng |
| Duyệt | Duyệt plan, rồi dừng sau mỗi giai đoạn | Phát hiện sai hướng sớm |
| Tiến độ | File `<plan>.tien_do.md` và lệnh `/tien-do` | Phiên mới đọc là làm tiếp được |
| Kiểm tra | Theo vùng bị chạm, không chạy hết mọi lúc | Test đầy đủ mất nhiều phút |
| Chặn lệnh | Hook chặn vừa đủ, không hỏi từng lệnh | Hỏi nhiều quá thì sẽ bấm đồng ý mà không đọc |
| Dữ liệu thật | Được mở để biết cấu trúc, cấm đưa vào repo | Cần biết tên cột và dạng lỗi, nhưng không được lộ nội dung |
| Git | Commit, push, PR chỉ khi được bảo; không worktree | Tôi muốn tự quyết thời điểm |
| Agent phụ | Ba agent chạy Sonnet: tìm web, đọc code, viết tài liệu | Việc đọc nhiều tốn chỗ và tiền ở phiên chính; review vẫn dùng model của phiên chính |
| Ghi công AI | Tắt | Commit và PR đứng tên tôi |

## Về cách đóng gói

- **Quy tắc của dự án thật không vào Git:** repo là public, còn tên nhánh, lệnh và cách chạy là chuyện nội bộ của dự án.
- **Manifest** (`~/.claude/cwf-manifest.json`) ghi mã băm (dấu vân tay của nội dung) từng file đã cài. Nhờ đó `cwf check`
  biết file nào bị sửa tay, và `cwf uninstall` chỉ gỡ đúng file của mình.
- **Cập nhật bằng `git pull`** thay vì tải file qua mạng, vì Git kiểm được nội dung và lịch sử; không cần tự viết phần tải.
- **Test hook trước khi bật:** hook hỏng sẽ chặn mọi thao tác của Claude.
- **`settings.json` ghi sau cùng khi cài, sửa đầu tiên khi gỡ:** không có lúc nào hook trỏ tới file chưa có.
