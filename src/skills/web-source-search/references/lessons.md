# Lessons from real runs (Vietnamese government sites, 12/2026)

## Contents
1. Search engines behind SearXNG
2. Probing a candidate site
3. TLS: missing intermediate certificate
4. Sites that need JavaScript
5. Blocks you must not work around
6. Judging whether a lead is worth a crawler
7. Pitfalls in what a search finds

## 1. Search engines behind SearXNG
- Run `scripts/test_engines.py` first; results change week to week and by server IP.
- Observed: yandex OK (best `.gov.vn` coverage, honours `site:`), yahoo OK but gets *suspended* after a few quick
  queries and errored on `filetype:`; google "access denied"; duckduckgo/startpage/mojeek/presearch CAPTCHA;
  qwant access denied; bing returned unrelated pages (bot page); brave returned relevant titles but URLs were
  `/go/v1/<token>` click-tracking redirects that cannot be reopened - the real URL is not in Brave's payload
  (only `meta_url.hostname`), so drop brave unless SearXNG's engine is fixed upstream.
- A suspended/blocked engine just returns zero results; watch `unresponsive_engines` in the JSON.
- Keep `delay_seconds` around 8 for batch runs.

## 2. Probing a candidate site
Quick checks, in this order (plain HTTP with the crawler's own user agent, a few requests, spaced out):
1. `robots.txt` - allowed? (some sites put it behind the same JS cookie check as pages: read it with the browser).
2. Home page: list `<a>` whose text/href matches the content type (e.g. `hỏi đáp|giải đáp|trả lời|kiến nghị|
   vướng mắc|hoi-dap|tra-loi`). Strip `nav, header, footer` first or menus drown the signal.
3. The section page: count item links (anchors with long text), find the pager ("Cuối", `Page=`, `?page=`,
   `/trang-2`), read the last page number -> size estimate = pages x items per page.
4. One detail page: where are question / answer / answerer / date? Are full texts in HTML or in attachments
   (`/Attachments/`, `.pdf`, `.docx`)? Does the page show personal data (asker names) that a parser must drop?
5. If the HTML has no content (tiny body, `<script>` only, SPA bundle), render it with Playwright (section 4).
   For SPAs, the JS bundle often names the JSON API endpoints (`grep -o '"/[a-z/-]*list[a-z-]*"'`); only call such
   endpoints if they are the public ones the page itself uses and the site does not block automated clients.

## 3. TLS: missing intermediate certificate
Symptom: curl error 60 / Python `SSLError: unable to get local issuer certificate`, while browsers open the site
(browsers fetch missing intermediates via AIA; curl/requests do not). Fix without disabling verification:
```bash
echo | openssl s_client -connect HOST:443 -servername HOST 2>/dev/null > s.txt
grep -E ' s:| i:' s.txt                                  # leaf issued by an intermediate that was not sent
aia=$(openssl x509 -in s.txt -noout -text | grep -oE 'CA Issuers - URI:http[^ ]*' | sed 's/.*URI://')
curl -s "$aia" -o int.der && openssl x509 -inform der -in int.der -out int.pem
cat /etc/ssl/certs/ca-certificates.crt int.pem > ca-bundle.pem   # then requests: verify="ca-bundle.pem"
```
Never use `-k` / `verify=False`; a safety reviewer will (rightly) block it.

## 4. Sites that need JavaScript
- Signs: body is `<script>document.cookie=...;location.reload()</script>` (cookie check), or an empty SPA shell.
- Install once: `pip install playwright && playwright install chromium` (browser goes to `~/.cache/ms-playwright`,
  no root; system libs libnss3/libgbm usually already present). Launch headless Chromium with the crawler's own user
  agent; wait for `load`, then `networkidle` briefly, then read `page.content()`. Download attachments with
  `context.request.get(url)` so cookies are shared.
- Reuse the crawler's cache/logging for browser fetches so raw pages are kept and logged like the rest.

## 5. Blocks you must not work around
- WAF pages ("Request Rejected", F5 support ID), 403 on every page, CAPTCHA: the operator has chosen to refuse
  automated clients. Report it and suggest requesting data/access from the site owner. Do not spoof user agents,
  hide headless mode, replay browser cookies, or forge Origin/Referer to get past it. (Example: dichvucong.gov.vn
  rejected both curl and headless Chromium -> stopped.)
- Occasional 403 after many quick requests is rate limiting: slow down and retry those URLs later once.
- 5xx (502/503) is the server being unwell: retry later, don't hammer.

## 6. Judging whether a lead is worth a crawler
- Many "Hỏi đáp" menu items lead to a submission form only, or "Chưa cập nhật nội dung". Check before promising.
- Scanning numeric IDs can look big and be mostly empty (vksndtc: 4,758 ItemIDs -> 251 answered Q&A).
- Category codes listed in a dropdown can be empty (pbgdpl: Tố tụng hình sự code returned nothing; content was all
  under the broad "Hình sự" code). Probe page 1 of each code before configuring it.
- Check who answers: newspaper Q&A columns are often answered by lawyers (not an official source).
- Check recency: an official archive may stop years ago (quochoi.vn voter-petition replies end in 2018-2019);
  newer copies may live on provincial sites (Đoàn ĐBQH tỉnh, city portals).
- Regional portals (e.g. `pbgdpl.<province>.gov.vn`, `vks<province>.gov.vn`) are where region x content-type
  queries pay off; one generic parser per portal family often covers many provinces.

## 7. Pitfalls in what a search finds
- The same page appears under several URL forms (with/without `www`, query strings, `#fragment`); normalise
  before comparing with known URLs.
- High LLM scores on pages already crawled are expected - the "already known" flag is what separates new leads.
- Titles like "Trang thông tin Phổ biến giáo dục pháp luật" (generic site title) hide good pages; look at the URL
  path too.
