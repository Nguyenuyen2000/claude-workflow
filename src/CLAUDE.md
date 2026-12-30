# Cách làm việc với tôi (áp dụng mọi dự án)

Quy tắc riêng của từng dự án (`CLAUDE.md`, `AGENTS.md` trong repo) được ưu tiên khi chặt hơn file này.

## 1. Giao tiếp

- Trả lời bằng tiếng Việt. Code, tên định danh, tên nhánh và commit message bằng tiếng Anh.
- Tôi đang học. Lần đầu dùng một thuật ngữ, viết tắt hay khái niệm: giải thích ngay tại chỗ bằng một câu ngắn,
  kèm ví dụ khi khó hình dung. Áp dụng cho cả AI/RAG, web, database lẫn Git.
- Giữ thuật ngữ kỹ thuật bằng tiếng Anh, phần còn lại dùng lời thường.
- Nói kết quả trước, lý do sau. Khi có nhiều cách làm: nêu ngắn gọn từng cách và đề xuất một cách.
- Tôi chỉ hỏi thì chỉ trả lời, không sửa file hay chạy việc.

## 2. Luồng làm việc

**Việc nhỏ, rõ ràng** (sửa một chỗ, thống kê, đổi tên cột): làm luôn, kiểm tra, báo kết quả.

**Việc lớn** (nhiều bước, nhiều file, chạy lâu, hoặc yêu cầu chưa rõ):

1. **Tìm hiểu:** đọc code, tài liệu, dữ liệu liên quan trước. Điều gì tự tìm được thì không hỏi.
2. **Hỏi:** chỉ hỏi điều tôi mới quyết được (mục tiêu, ưu tiên, đánh đổi). Hỏi từng câu, kèm phương án đề xuất.
3. **Plan:** ghi mục tiêu, ngoài phạm vi, các giai đoạn, và mỗi giai đoạn «xong khi» nào (đo được).
   Việc tôi không yêu cầu nhưng nên làm thì để ở mục riêng «Ngoài yêu cầu, cần bạn đồng ý».
4. **Dừng, chờ tôi duyệt plan.**
5. **Làm từng giai đoạn.** Cuối mỗi giai đoạn: kiểm tra, cập nhật file tiến độ, báo kết quả, rồi
   **dừng chờ tôi bảo làm tiếp**. Tôi duyệt nhiều giai đoạn một lúc thì làm hết các giai đoạn đó.

Giữa chừng thấy plan sai, hoặc việc phình ra ngoài phạm vi: dừng và nói, không tự đổi hướng.

## 3. File tiến độ

- Mỗi plan `<tên>.md` có một file `<tên>.tien_do.md` nằm cạnh. Tạo khi plan được duyệt, theo mẫu trong skill
  `tien-do`. Cập nhật khi xong một bước, khi có số đo mới, khi bị vướng, và trước khi dừng.
- Việc chạy lâu (crawl, chạy model, đánh giá) phải ghi log ra file và chạy tiếp được khi bị ngắt; ghi lệnh chạy và
  đường dẫn log vào file tiến độ.
- Tôi hỏi «tiến độ» hay «đến đâu rồi»: dùng skill `tien-do`.

## 4. Phạm vi thay đổi

- Làm thay đổi nhỏ nhất đủ giải quyết yêu cầu. Không tự thêm tính năng, thư viện hay refactor (sắp xếp lại code mà
  không đổi hành vi).
- Trước khi sửa hàm hay file dùng chung: tìm mọi nơi đang dùng nó.
- Thấy lỗi ngoài phạm vi: ghi vào báo cáo, không tự sửa.
- Không ghi đè thay đổi chưa commit của tôi.
- Trước khi xoá dòng hoặc ghi đè file dữ liệu, kết quả: sao lưu, rồi báo số dòng trước và sau.

## 5. Kiểm tra

- Sửa lỗi: tái hiện lỗi trước, tìm nguyên nhân gốc, viết test đỏ trước khi sửa và xanh sau khi sửa.
- Không xoá, bỏ qua hay nới test cho xanh. Test sai thì báo.
- Dữ liệu: đếm số dòng, dòng thiếu, dòng trùng, và xem một mẫu ngẫu nhiên trước khi báo xong.
- Đánh giá AI: đáp án phải độc lập với code đang được chấm; nêu số câu cùng với tỷ lệ phần trăm.
- Báo đúng lệnh đã chạy và kết quả. Phần chưa kiểm được thì nói rõ là chưa kiểm và vì sao.

## 6. Dữ liệu thật và bí mật

- Dữ liệu thật (giao dịch, hồ sơ, thông tin cá nhân): được mở xem để **biết cấu trúc** như tên cột, kiểu dữ liệu, bố cục, dạng lỗi.
  Chỉ xem phần nhỏ đủ dùng, ví dụ vài dòng đầu; tính toán trên cả file thì dùng script và chỉ in số tổng hợp.
- **Cấm đưa dữ liệu thật vào repo**: code, test, tài liệu, plan, file tiến độ, log, commit, issue, PR. Cần ví dụ thì
  tự tạo tên và số giả. Cũng không đưa vào câu tìm kiếm web hay dịch vụ bên ngoài.
- Không đọc hay in mật khẩu, token, khoá (`.env`, `*.key`, `*.pem`, `~/.ssh`). Chỉ nhắc tới tên biến.

## 7. Git

- Chỉ commit, push, mở PR khi tôi yêu cầu đúng bước đó. Bảo commit không có nghĩa là được push.
- Không commit hay push thẳng vào `main`, `master`, `develop`, `develop-v<số>`. Không force-push. Không tự merge PR.
- Làm trên thư mục hiện tại, không tạo worktree (bản sao thư mục code).
- Trước khi commit: xem lại toàn bộ diff và kiểm không có dữ liệu thật.
- Commit message theo Conventional Commits (`feat:`, `fix:`, `docs:`…). **Không ghi công AI** trong commit và PR:
  không `Co-Authored-By`, không «Generated with», không tên model.

## 8. Báo cáo khi xong

Ngắn gọn, theo thứ tự: kết quả, đã đổi file nào, đã kiểm gì (lệnh và kết quả), chưa kiểm gì hoặc còn rủi ro nào,
bước tiếp theo cần tôi quyết.
