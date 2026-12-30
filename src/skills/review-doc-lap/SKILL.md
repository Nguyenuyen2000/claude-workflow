---
name: review-doc-lap
description: Nhờ một agent khác, chưa biết cách làm của phiên này, đọc lại thay đổi chưa commit hoặc của nhánh, rồi tự kiểm chứng từng góp ý trước khi báo. Dùng khi người dùng nói "review giúp", "đọc lại code", "xem có lỗi gì không", hoặc sau khi sửa code lớn và người dùng đồng ý review.
argument-hint: "[nhánh, file, hoặc để trống = thay đổi chưa commit]"
---

# Review độc lập

Người viết code dễ bỏ qua lỗi của chính mình, nên người review phải bắt đầu từ yêu cầu và diff, không từ lời giải thích
của phiên này.

## 1. Chuẩn bị

- Phạm vi: tham số, hoặc `git diff HEAD` cộng file mới chưa theo dõi. Diff rỗng thì nói và dừng.
- Lấy **yêu cầu gốc**: issue, plan, tiêu chí «xong khi», lời người dùng.
- Diff lớn (trên khoảng 1.500 dòng) thì chia theo vùng, tối đa 3 agent chạy song song.
- Ghi lại `git status --short` để so sau review.

## 2. Giao cho agent mới

Dùng công cụ Agent, loại `general-purpose` (không dùng `fork`, vì nó mang theo suy nghĩ của phiên này). Đưa cho agent:

- thư mục dự án, lệnh lấy diff, danh sách file mới, yêu cầu gốc;
- quy tắc review của dự án («Code Review Rules» trong `AGENTS.md` nếu có);
- **không** đưa kết luận hay chỗ mình nghi ngờ;
- lệnh: chỉ đọc, không sửa file, không chạy gì làm đổi dữ liệu, Git hay container;
- đầu ra mỗi góp ý: `file:dòng`, mức độ, kịch bản hỏng cụ thể (đầu vào → kết quả sai), cách sửa.

Cần tìm: làm thiếu hoặc sai yêu cầu; logic, trường hợp biên; quyền và nhật ký; nơi gọi chưa cập nhật; test thiếu hoặc
tự lấy kết quả của code làm đáp án; dữ liệu thật, mật khẩu lọt vào diff; thay đổi ngoài phạm vi. Không báo sở thích
trình bày.

## 3. Kiểm chứng

Mở đúng chỗ của từng góp ý, tự dựng lại kịch bản hỏng (đọc code hoặc chạy một ví dụ nhỏ ở thư mục tạm). Xếp vào: **xác
nhận**, **chưa chắc** (nói thiếu gì), hoặc **bác bỏ** (vì sao). Kiểm `git status` không đổi so với trước.

## 4. Báo

Câu đầu: có nên commit / mở PR chưa. Rồi các lỗi đã xác nhận, nặng trước; mỗi lỗi giải thích hậu quả bằng lời thường.
Góp ý bị bác bỏ chỉ ghi số lượng. **Không tự sửa**: hỏi người dùng muốn sửa mục nào.
