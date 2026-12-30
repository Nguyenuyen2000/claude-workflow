---
name: llm-extraction-prompt
description: Write and harden prompts that make a local LLM (Qwen via vLLM / any OpenAI-compatible endpoint) extract, classify or name things from documents for a dataset - question/answer/legal-basis/date extraction, classification and difficulty labels, reading a form's title to rename files, scoring search results, filling a missing piece of text - with JSON-schema output, prompt-versioned cache, and code that verifies every quoted value against the source so the model cannot invent content. Use this whenever the user wants to "viết prompt", "sửa prompt", "dùng LLM/Qwen để trích xuất / tách / phân loại / đặt tên / chấm điểm", asks whether to change the code or only the prompt, complains that LLM output is truncated, invented, inconsistent or missing pieces, or wants to combine rules with an LLM - even if they never say "prompt".
---

# Prompts for LLM extraction

The model is a fast, tireless but unreliable reader. The prompt tells it *where to look and what to point at*; code
decides what is accepted. Every value that claims to come from the document is checked against the document, and
every check has a rule-based fallback and a note for the human reviewer. Treat that split as the design, not as
an afterthought.

`scripts/llm_extract.py` holds the reusable parts (client with cache, verifiers). `references/patterns.md` has
prompt fragments, schema examples and the failure cases that produced each rule - read it before writing a new
prompt or when output looks wrong.

## Workflow

### 1. Pin down the task as fields
For each output field decide its *kind*, because the kind determines prompt wording and verification:

| Kind | Example | Ask the model for | Code then |
|---|---|---|---|
| Span (verbatim) | question, answer, form title | the first and last 8-12 words, or the exact sentence | cuts the span from the source / fuzzy-matches ≥ 0.9; extends a cut to the end of the sentence |
| Reference | "Điều 173 BLHS 2015" | structured parts (điểm, khoản, điều, văn bản) | requires the article number to appear in the text; expands names by rule |
| Date | date asked, date issued, date of the act | value + the quoted snippet containing it | snippet must be in the text and contain the date's numbers |
| Label | domain, category, difficulty | one value from an enum, with criteria in the prompt | rejects values outside the enum; keeps the rule label beside it |
| Generated | a missing question sentence | one short sentence, rules for what it may contain | checks shape (ends with "?", length), no numbers absent from the source; flags it as generated |
| Personal data | names, phone numbers to hide | verbatim strings | keeps only strings present in the text, then anonymises |

If a field can be computed by a rule reliably (a page date, a document number), compute it and give it to the
model as context instead of asking for it.

### 2. Write the prompt
- System prompt: role + one bullet per field with the decision criteria and a short example. Say what to drop
  ("bỏ quốc hiệu, chỗ chấm để điền, chú thích (1)") as explicitly as what to keep.
- Spans: "CHÉP NGUYÊN VĂN ... không viết lại". Never ask the model to rewrite text that will be shown as the
  source's words.
- Labels: give each enum value a concrete test ("Dễ: đáp án nằm thẳng ở một điều luật"). Ask for a one-line reason
  when a human will review the label.
- Give the model the metadata it needs to decide (page date and *its type*, agency on the page, title), labelled.
- Use `response_format: json_schema` with `enum`s and `required`, temperature 0, and disable thinking
  (`chat_template_kwargs: {enable_thinking: false}`) for extraction - it saves most of the tokens.
- Separate tasks that run on different subsets or change at different times into separate calls with their own
  version string, so changing one does not invalidate the cache of the other.

### 3. Verify in code, fall back to rules
Use the helpers in `scripts/llm_extract.py` (`khop_nguyen_van`, `cat_theo_moc`, `kiem_ngay`, `chu_co_trong`,
`so_co_trong`). For every rejected value: fall back to the rule result, and append a note saying what was
rejected and why. Keep the rule result in its own column next to the LLM one so reviewers can compare. Do not
silently "fix" an LLM value with a guess - either it verifies, or it is replaced and annotated.

### 4. Cache and version
Cache key = sha256 of `[PROMPT_VERSION, model, messages]`. Bump the version string on every prompt or schema
change; that is the only invalidation. Expect a full re-run after a bump - estimate its duration and run it in the
background. Watch the server's `finish_reason=length` counter (vLLM `/metrics`) and raise `max_tokens` when new
fields are added.

### 5. Test on a sample before the full run
Pick one random record per source (plus any record the user complained about) and print, for each field: the
source text, the LLM value, the verified value, the rule value and the notes. Read them. Typical problems that only
show up here: the model filled a blank in a template title, anchors stopped mid-sentence, the "question" field
on one site holds only the lead paragraph. Fix the prompt *or* the parser - often the real bug is upstream of the
LLM (wrong HTML element, truncated input).

### 6. Audit the full run
Count, per source: empty fields, rejected values, spans not ending a sentence, labels distribution (a 885/466/9
split of Vừa/Dễ/Khó means the criteria are too soft), outputs that still contain lead-ins or placeholders. Report
the numbers and a few rows to the user; state what is generated rather than quoted.

## Answering "do I need to change code or only the prompt?"
Only the prompt (and its version): wording, criteria, examples. Prompt + schema + code: a new field, a new kind of
field, a change in how output is verified or used. Code only: wrong input given to the model (parser bug,
truncation), or post-processing (cutting, capitalisation, fallback order).

## Boundaries
- The LLM proposes; humans approve. Mark generated text as generated in the output files.
- Never send personal data to a remote model the user has not approved; prefer the local endpoint.
- Do not store personal data the model found - store counts, and anonymise the text.
