# Patterns and failure cases

From a crawling project (Vietnamese criminal-law Q&A and blank forms, Qwen4-35B-A3B on vLLM, 12/2026).
Each rule below exists because the failure happened.

## Contents
1. Schema skeleton
2. Prompt fragments by field kind
3. Failure cases and fixes
4. Rule + LLM combination order
5. Sample-review script outline

## 1. Schema skeleton

```python
SCHEMA = {"type": "object", "properties": {
    "linh_vuc": {"type": "string", "enum": ["Hình sự", "Tố tụng hình sự", "Thi hành án hình sự", "Khác"]},
    "ly_do": {"type": "string", "description": "một câu"},
    "phan_loai": {"type": "string", "enum": ["Pháp luật", "Thủ tục", "Thời hạn", "Định tội"]},
    "do_kho": {"type": "string", "enum": ["Dễ", "Vừa", "Khó"]},
    "cau_hoi_dau": {"type": "string", "description": "8-12 chữ ĐẦU, chép nguyên văn"},
    "cau_hoi_cuoi": {"type": "string", "description": "8-12 chữ CUỐI, chép nguyên văn"},
    "dap_an": {"type": "string", "description": "câu kết luận, chép NGUYÊN VĂN"},
    "can_cu": {"type": "array", "items": {"type": "object", "properties": {
        "diem": {"type": "string"}, "khoan": {"type": "string"}, "dieu": {"type": "string"},
        "van_ban": {"type": "string"}}, "required": ["dieu", "van_ban"]}},
    "ngay_phat_hanh": {"type": "object", "properties": {"ngay": {"type": "string"}, "trich": {"type": "string"}},
                       "required": ["ngay", "trich"]},
    "thong_tin_ca_nhan": {"type": "array", "items": {"type": "string"}},
}, "required": [...all keys...]}
```
Put every key in `required`; optional keys get skipped silently by some models.

## 2. Prompt fragments by field kind

Span by anchors (long text):
> cau_hoi_dau, cau_hoi_cuoi: đoạn CÂU HỎI THẬT (gồm cả tình huống người hỏi kể), bỏ tiêu đề lặp lại, lời chào,
> tên người hỏi. Có cả dòng tiêu đề ngắn lẫn đoạn hỏi chi tiết thì lấy đoạn chi tiết. Chép NGUYÊN VĂN 8-12 chữ đầu
> và 8-12 chữ cuối để chương trình tự cắt; không viết lại. Phần này chỉ là tiêu đề, tin tức thì để "".

Short verbatim value (title of a form):
> TÊN BIỂU MẪU chép NGUYÊN VĂN: loại văn bản (QUYẾT ĐỊNH, BIÊN BẢN, LỆNH...) nối với dòng nội dung ngay sau nó.
> Bỏ quốc hiệu, tên cơ quan, số, ngày, chỗ chấm để điền, chú thích (1) (2). Không viết lại, không thêm chữ.

Reference:
> van_ban ghi TÊN ĐẦY ĐỦ kèm năm hoặc số hiệu, đúng văn bản mà bài viện dẫn cho điều đó ("Bộ luật Hình sự 2015",
> "Nghị định 144/2021/NĐ-CP"). Bài viết "Bộ luật này" thì là văn bản vừa nêu trước đó. Văn bản nêu không kèm điều
> thì dieu = "". Không bịa văn bản, điều luật.

Date with snippet (and what is NOT the date):
> ngay_phat_hanh: ngày cơ quan trả lời / ban hành văn bản giải đáp, nếu bài NÊU RÕ. Ngày viện dẫn luật, ngày xảy ra
> sự việc KHÔNG phải. trich chép nguyên văn cụm chứa ngày. Không nêu thì "" (chương trình tự lấy ngày trên trang).

Label with criteria:
> do_kho: "Dễ" nếu chỉ cần tra một quy định; "Vừa" nếu phải đối chiếu tình huống với hai quy định trở lên;
> "Khó" nếu nhiều hành vi, nhiều người, chuyển tiếp luật cũ - mới, nhiều quan điểm, vướng mắc thực tiễn.

Generated piece (separate call, separate version):
> Phần CÂU HỎI chỉ nêu tình huống / kiến nghị mà chưa có câu hỏi. Viết MỘT câu hỏi ngắn (dưới 40 chữ), đúng điều
> phần TRẢ LỜI giải đáp. Chỉ dùng thông tin trong bài, không thêm số liệu, tên, điều luật; không nêu đáp án.
> Kết thúc bằng dấu "?".

Scoring search results:
> criteria must name the topic AND who answers ("câu hỏi hình sự do cơ quan nhà nước trả lời"); a vague criterion
> scores every Q&A page high whatever its subject.

## 3. Failure cases and fixes

| Symptom | Cause | Fix |
|---|---|---|
| Answer = "Về nội dung này, Bộ Công an trả lời như sau:" | rule picked the lead-in | skip lead-ins (short, ends with ":"); if the chosen answer ends with ":", append the following paragraphs verbatim |
| Question ends "...sẽ bị xử lý như" | end anchor stopped mid-sentence | after cutting, extend to the next `.?!…` within 400 chars (`cat_theo_moc(..., het_cau=True)`) |
| Question has only the situation, no question | parser took the page's lead paragraph (sapo); the full question was in the body before "Trả lời:" | fix the parser, re-parse cached pages (no re-download) |
| Kiến nghị / vướng mắc has no question at all | source format | separate generation call + checks + "do LLM viết thêm" note |
| Form title "Thay đổi người thực hành..." not in file | model filled a template blank "Thay đổi ... thực hành" | accept only if exactly one word is missing and it is not in the first two words; drop that word; note it |
| Form names nearly identical (001-003 "Yêu cầu tương trợ tư pháp") | letters (công văn, công hàm) have no title line, the model read the subject line | if the title's first words are not an upper-case line in the file, use the package file name with abbreviations expanded |
| Article cited but law not named / year ambiguous | "Điều 173 BLHS" | ask for `luat_ap_dung` (1999 vs 2015) and use it to pick the year; mark "(cần kiểm văn bản)" when the named law is absent from the text |
| Date of the act reported as date asked | prompt did not say which dates are NOT the target | list negative examples in the prompt; verify snippet |
| `finish_reason=length` grows | more fields | raise `max_tokens`, keep `ly_do` fields to one sentence |
| Label distribution skewed | soft criteria | tighten criteria with concrete tests, re-run on a sample |
| Names left in text ("Chị A ở ... hỏi:") | not a full name, PII check missed it | rule strips "X ở ... hỏi:" prefix; PII list kept as verbatim strings |

## 4. Rule + LLM combination order
1. Rules produce a baseline for every field (works without the LLM).
2. LLM output is verified field by field; verified values replace the baseline, the baseline is kept in a
   `*_quy_tac` column.
3. Deterministic clean-up after the LLM (strip "Xin hỏi,", capitalise, normalise dates `dd/mm/yyyy`).
4. Optional generation step for records still incomplete, flagged.
5. Notes column collects every replacement and rejection.

## 5. Sample-review script outline
```python
rows = build_rows(records)                 # rule baseline
pick = [random.choice(v) for v in by_source.values()] + complained_about
llm.apply(pick, cfg)                       # uses the cache, so repeat runs are free
for r in pick:
    print(source, url); print("GỐC:", original); print("LLM:", value); print("QUY TẮC:", rule_value)
    print("GHI CHÚ:", [n for n in notes if "LLM" in n])
```
Then audit the full run with counts per source (empty, rejected, not ending a sentence, label distribution).
