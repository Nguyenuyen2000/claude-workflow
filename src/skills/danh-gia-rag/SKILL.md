---
name: danh-gia-rag
description: Chấm điểm hệ thống hỏi đáp hoặc tìm kiếm (retrieval - tìm đúng tài liệu không, answering - trả lời đúng không), so với lần chạy trước và liệt kê câu sai theo nguyên nhân. Dùng khi người dùng nói "đánh giá retrieval", "chấm câu trả lời", "so sánh hai cấu hình", "recall bao nhiêu", "kết quả thử nghiệm", "agent trả lời đúng chưa", hoặc khi vừa đổi prompt, model, chunk, index.
argument-hint: "[hệ thống hoặc hai lần chạy cần so]"
---

# Đánh giá RAG

RAG gồm hai bước: tìm tài liệu (retrieval) rồi viết câu trả lời từ tài liệu đó (answering). **Chấm riêng hai bước**: trả
lời sai vì không tìm thấy khác hẳn trả lời sai dù đã tìm thấy.

## 1. Chốt trước khi chạy

- Câu hỏi cần trả lời, chỉ số chính (một chỉ số) và mốc so sánh. Chốt trước để không chọn chỉ số đẹp sau khi xem kết quả.
- Dùng công cụ chấm có sẵn của dự án trước (tìm thư mục `eval/`, lệnh `make eval-*`, các file như `metrics.py`,
  `bootstrap.py`). Chỉ viết mới khi không có.
- Tách tập: `dev` để chỉnh, `test` / `heldout` **chỉ để đo lần cuối**, không đọc câu sai của nó để sửa prompt.
- Bộ câu hỏi: kiểm nhãn trống, câu trùng, câu lọt từ dev sang test, đáp án có dựa vào tài liệu trong kho không. Đáp án
  không được lấy từ chính hệ thống đang chấm.

## 2. Chạy

Chạy thử 5–10 câu, xem tận mắt, rồi mới chạy hết. Ghi kèm mỗi lần chạy: model, prompt, cấu hình, phiên bản kho, ngày,
seed. Có cache, chạy tiếp được, log ra file. GPU dùng chung: xem `nvidia-smi` trước, không dừng tiến trình của người khác.
Câu lỗi hoặc hết giờ vẫn tính vào mẫu số và báo riêng.

## 3. Chỉ số

| Bước | Chỉ số | Nghĩa dễ hiểu |
|---|---|---|
| Retrieval | Recall@k | Trong các tài liệu cần có, bao nhiêu phần nằm trong k kết quả đầu |
| | Full@k | Bao nhiêu câu tìm **đủ** mọi tài liệu cần |
| | MRR | Tài liệu đúng đầu tiên đứng cao tới đâu (1 = luôn đứng đầu) |
| Answering | Đúng ý | Đủ các ý bắt buộc của đáp án, không có ý sai |
| | Có căn cứ | Mỗi nhận định có trong tài liệu được đưa vào; trích dẫn trỏ đúng chỗ |
| | Từ chối đúng | Không có căn cứ thì nói không có; có căn cứ thì không từ chối oan |

Số, ngày, tên điều luật: so bằng code. Phần còn lại dùng LLM chấm theo thang rõ ràng, không cho biết câu nào của hệ nào,
và tự đọc lại ít nhất 20 câu để biết LLM chấm lệch bao nhiêu; chưa đọc thì ghi «điểm LLM, chưa kiểm tay».

## 4. So hai lần chạy

Cùng tập câu, so theo từng câu. File JSONL mỗi dòng `{"id": …, "<chỉ số>": số, "<nhóm>": …}`:

```bash
python3 ~/.claude/skills/danh-gia-rag/scripts/so_sanh.py cu.jsonl moi.jsonl --chi-so recall10 --nhom linh_vuc
```

Khoảng tin cậy 95 % chứa số 0 thì nói «chưa đủ bằng chứng là tốt hơn», không nói «cải thiện». Nhóm dưới 30 câu chỉ để
tham khảo.

## 5. Phân tích câu sai

Đọc 20–30 câu sai chọn ngẫu nhiên theo seed, xếp vào: không có trong kho; có nhưng không tìm ra; tìm ra nhưng xếp thấp;
sai phiên bản; có đủ tài liệu mà trả lời sai; bịa; đáp án mẫu sai. Đếm từng loại: loại nhiều nhất chỉ ra việc nên làm tiếp.

## 6. Báo

Trả lời câu hỏi ở mục 1 trước. Bảng: cấu hình, số câu, chỉ số chính, chênh lệch và khoảng tin cậy, thời gian mỗi câu.
Rồi các loại lỗi, vài ví dụ (che dữ liệu thật), điều chưa kết luận được và **một** bước tiếp theo đề xuất.
