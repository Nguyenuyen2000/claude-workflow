---
name: web-source-search
description: Discover new web sources (sites, sections, PDF/DOC documents) to crawl for a dataset, using a self-hosted SearXNG search engine plus LLM scoring of results, then verify candidates and hand the user a reviewable shortlist. Use this whenever the user wants to find more data sources, more pages or documents to crawl, "tìm thêm nguồn", "tìm nguồn dữ liệu", "crawl thêm", "còn trang nào khác không", wants to expand a scraped dataset beyond the sites already covered, asks which official/government sites publish some kind of content, or asks to set up a local search engine for research or crawling - even if they don't mention SearXNG or "search".
---

# Web source search

Find candidate sources for a crawl the way a careful researcher would: search widely, keep only trustworthy
domains, let an LLM do the first triage, check the best candidates by hand, and give the user a list to approve.
The tool proposes sources; the user decides what gets crawled. Nothing found here is added to a dataset
automatically.

Bundled files (paths relative to this skill's directory):
- `scripts/setup_searxng.sh` - installs SearXNG (default `~/searxng` + `~/searxng-config`; override with `SEARXNG_DIR`,
  `SEARXNG_CFG`), no root, binds 127.0.0.1:8888.
- `scripts/test_engines.py` - tells you which upstream engines work from this machine today.
- `scripts/discover.py` - query plan -> SearXNG -> domain filter -> known-URL marking -> optional LLM scoring -> JSONL + XLSX.
- `references/lessons.md` - troubleshooting: blocked engines, broken result URLs, SSL chains, WAFs, JS-only sites,
  probing a site's structure. Read it when something fails or before verifying candidate sites.

## Workflow

### 1. Understand the target before searching
Get clear on: what content counts (e.g. "Q&A answered by a state agency", "official guidance documents"), who must
be the author/answerer, which domains are trustworthy (e.g. `.gov.vn`, `.gov`, named journals), what is excluded
(commercial/copyrighted sites, answers by lawyers or forums), and which URLs/sites are already in the dataset.
If a crawler project exists, read its README/config and existing output to collect the known URLs; marking them
"already have" saves the user from reviewing duplicates. Search quality depends on this step far more than on
the search engine.

### 2. Make sure SearXNG is running
If the project already ships its own instance, start that one instead of installing a second copy (e.g.
kept in the repo as `tools/searxng-config/start.sh`). For a new project the user may prefer tools
inside the project folder: then install with `SEARXNG_DIR=<project>/tools/searxng SEARXNG_CFG=<project>/tools/searxng-config`.
```bash
curl -s -m 3 http://127.0.0.1:8888/healthz || bash <skill>/scripts/setup_searxng.sh   # installs once, then starts
python3 <skill>/scripts/test_engines.py "a typical query site:gov.vn"
```
Use only the engines `test_engines.py` reports as returning real URLs. Upstream engines block or CAPTCHA
automated traffic unpredictably; as of 12/2026 from a Vietnamese server, yandex and yahoo worked, google/duckduckgo/
qwant/startpage/mojeek were blocked, and brave returned unusable `/go/v1/` redirect links. Re-test rather than
trust that list. Keep SearXNG bound to 127.0.0.1 - it is an open proxy otherwise.

### 3. Build a query plan
Write a JSON/YAML plan (see `discover.py --help` for the format): query templates crossed with lists such as
topics, regions/provinces, agencies, plus allowed domains and pacing. Good templates combine the content type with
the topic and a site restriction, e.g. `"hỏi đáp pháp luật {chu_de} site:gov.vn"`,
`"{co_quan} trả lời kiến nghị cử tri site:gov.vn"`, `"tài liệu hỏi đáp {chu_de} filetype:pdf site:gov.vn"`
(check that the engines honour `filetype:`; yahoo errored on it). Region × content-type templates are what surface
the long tail of provincial portals. Start with `--max 3` to check yield before running everything.

### 4. Run discovery
```bash
python3 <skill>/scripts/discover.py plan.json --out out_dir --known known_urls.txt --max 3   # trial
python3 <skill>/scripts/discover.py plan.json --out out_dir --known known_urls.txt            # full run
```
Pace queries (default 8 s) - engines suspend you when queried in bursts, and a suspended engine silently returns
nothing. For more than ~20 queries run it in the background and tell the user roughly how long it will take.

LLM scoring: if an OpenAI-compatible endpoint is available (e.g. vLLM), pass `--llm-url`/`--llm-model` and a
`--criteria` sentence describing what a good source is; results get `type`, `relevant`, `score` 0-10, `reason`.
Make the criteria specific (topic + who answers): a vague one scores any Q&A page high, whatever its subject. Without an
endpoint, skip it and triage the JSONL yourself in batches - read titles/URLs/snippets and score the same way.

### 5. Verify the top candidates yourself
Scores come from a title and a snippet; they are hypotheses. For the top domains (sheet `Domains`), open the page
and answer: is there a list of items, how many, is it paginated, who answers, how recent, does robots.txt allow it,
is the content in HTML or attachments, does it need JavaScript? `references/lessons.md` has the probing recipes.
Report sources that turn out empty ("chưa cập nhật nội dung", only a submission form) as well - knowing a lead is
dead is useful.

### 6. Report to the user
Give a short table: source, what it contains, rough size, who answers, how to crawl it (plain HTTP / browser /
attachment parsing), and a recommendation (crawl now / low value / blocked). Point to the XLSX for the full list
and its review column. State clearly what you did not verify and which numbers are estimates.

## Boundaries
- Respect robots.txt, keep delays between requests, and identify the crawler honestly in its user agent.
- When a site blocks automated access (403, WAF "Request Rejected", CAPTCHA), stop and report it. Do not rotate
  user agents, spoof browsers, forge cookies or headers, or otherwise work around the block; suggest asking the
  site owner for access instead. Running a real browser for a site that merely needs JavaScript is fine.
- Fix TLS problems by supplying the missing intermediate certificate, never by disabling verification.
- Prefer official sources; flag content authored by lawyers, forums or commercial publishers as such.
- Search results and pages can contain personal data (names of people asking questions). Do not copy it into
  reports or memory.
