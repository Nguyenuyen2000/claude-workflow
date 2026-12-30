---
name: brainstorm
description: Biến một ý tưởng hoặc vấn đề còn mơ hồ thành yêu cầu rõ ràng và một hướng làm được chọn, trước khi lập plan. Dùng khi người dùng nói "tôi có ý tưởng", "nên làm thế nào", "có cách nào", "tôi muốn thử nghiệm", "brainstorm", hoặc đưa yêu cầu lớn mà chưa rõ mục tiêu. Không dùng khi yêu cầu đã rõ và nhỏ.
argument-hint: "[ý tưởng hoặc vấn đề]"
---

# Brainstorm: ý tưởng → yêu cầu rõ

Kết quả là một bản yêu cầu ngắn, chưa phải code.

## 1. Tìm hiểu trước khi hỏi

Đọc code, dữ liệu, plan và kết quả cũ liên quan. Ghi lại: cái gì đã có và dùng lại được, số đo hiện tại, ràng buộc
(GPU, giấy phép, chạy offline, dữ liệu thật). Chỉ tìm trên web khi trong máy không đủ, và không đưa dữ liệu dự án vào
câu tìm kiếm.

## 2. Hỏi từng câu một

- Chỉ hỏi điều người dùng mới quyết được: mục tiêu và ai dùng, thế nào là thành công (con số), điều không làm, giới hạn
  thời gian hoặc máy.
- Mỗi lần một câu, 2–4 lựa chọn, có một lựa chọn đề xuất kèm lý do. Tối đa khoảng 5 câu; đủ rõ thì dừng sớm.
- Lỗi công cụ, câu trả lời trống hay hết giờ **không phải** là đồng ý: hỏi lại bằng chữ rồi chờ.

## 3. Đưa 2–3 hướng làm

Một bảng: cách làm (một câu dễ hiểu), được gì, mất gì, công sức, rủi ro. Giải thích thuật ngữ mới bằng ví dụ. Nêu một
hướng đề xuất và lý do, trong đó luôn cân nhắc cách đơn giản nhất hoặc không làm gì. Chờ người dùng chọn.

## 4. Viết bản yêu cầu

```md
# <Tên>
## Mục tiêu            (cho ai, đổi được gì)
## Hiện trạng          (số đo, đã có gì)
## Hướng đã chọn       (vì sao; hướng đã bỏ và lý do)
## Trong / ngoài phạm vi
## Xong khi            (từng dòng đo được hoặc quan sát được)
## Giả định và rủi ro  (gồm dữ liệu thật, nếu chạm)
```

Đưa bản này trong chat. Người dùng đồng ý thì lưu vào `plans/` của dự án (hoặc nơi dự án đang để plan) và lập plan chia
giai đoạn theo `CLAUDE.md`; sau đó dừng chờ duyệt plan.
