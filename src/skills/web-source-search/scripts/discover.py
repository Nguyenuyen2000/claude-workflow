#!/usr/bin/env python3
"""Discover candidate sources: query plan -> SearXNG -> allowed-domain filter -> mark known URLs ->
optional LLM scoring (OpenAI-compatible endpoint) -> candidates.jsonl + candidates.xlsx (if openpyxl).

    discover.py plan.json --out OUT_DIR [--known known_urls.txt] [--max N]
                [--llm-url http://127.0.0.1:2027/v1 --llm-model qwen4:35ba3b --criteria "..."]

plan.json (YAML also accepted if PyYAML is installed):
{
  "searx_url": "http://127.0.0.1:8888",
  "engines": ["yandex", "yahoo"],          # from test_engines.py
  "delay_seconds": 8,                      # between queries; bursts get engines suspended
  "pages": 1,                              # result pages per query
  "language": "vi-VN",
  "allowed_domains": [".gov.vn", "kiemsat.vn"],   # ".x" = suffix match, "x" = that host or its subdomains
  "templates": ["hỏi đáp pháp luật {topic} site:gov.vn", "{agency} trả lời kiến nghị cử tri site:gov.vn"],
  "lists": {"topic": ["trộm cắp tài sản", "ma túy"], "agency": ["Bộ Công an"]}
}
Each template is expanded over the lists whose {name} it contains (cartesian product if several).
--known: text file with one URL per line (already in the dataset); those rows get already_known=true.
LLM output per row: type (free label), relevant (bool), score 0-10, reason. Cached in OUT_DIR/llm_cache.jsonl.
"""
import argparse
import hashlib
import itertools
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TYPES = ["Q&A answered by an official body", "Q&A document (PDF/DOC)", "Official reply to petitions",
         "Official guidance / interpretation", "Practitioner article", "Listing/section page", "News",
         "Legislation text", "Other"]


def load_plan(p: Path) -> dict:
    text = p.read_text("utf-8")
    if p.suffix in (".yml", ".yaml"):
        import yaml
        return yaml.safe_load(text)
    return json.loads(text)


def expand(plan: dict) -> list[str]:
    out = []
    lists = plan.get("lists", {})
    for tpl in plan.get("templates", []):
        names = [n for n in re.findall(r"{(\w+)}", tpl) if n in lists]
        if not names:
            out.append(tpl)
            continue
        for combo in itertools.product(*(lists[n] for n in names)):
            out.append(tpl.format(**dict(zip(names, combo))))
    return list(dict.fromkeys(out))


def allowed(url: str, domains: list[str]) -> bool:
    host = urllib.parse.urlparse(url).hostname or ""
    for d in domains:
        if d.startswith("."):
            if host.endswith(d):
                return True
        elif host == d or host.endswith("." + d):
            return True
    return False


def search(plan: dict, q: str, page: int) -> list[dict]:
    qs = urllib.parse.urlencode({"q": q, "format": "json", "pageno": page, "language": plan.get("language", "all"),
                                 "engines": ",".join(plan.get("engines", []))})
    try:
        d = json.load(urllib.request.urlopen(f"{plan.get('searx_url', 'http://127.0.0.1:8888')}/search?{qs}",
                                             timeout=60))
    except Exception as e:  # noqa: BLE001
        print(f"  ! search failed: {e}", file=sys.stderr)
        return []
    if d.get("unresponsive_engines"):
        print(f"  ! unresponsive: {d['unresponsive_engines']}", file=sys.stderr)
    return d.get("results", [])


def llm_scorer(url: str, model: str, criteria: str, cache_path: Path):
    cache = {}
    if cache_path.exists():
        for line in cache_path.read_text("utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                cache[d["key"]] = d["out"]
    fh = open(cache_path, "a", encoding="utf-8")
    schema = {"type": "object", "properties": {
        "type": {"type": "string", "enum": TYPES}, "relevant": {"type": "boolean"},
        "score": {"type": "integer", "minimum": 0, "maximum": 10},
        "reason": {"type": "string", "maxLength": 300}}, "required": ["type", "relevant", "score", "reason"]}
    system = ("You triage web search results to find data sources. Judge only from URL, title and snippet. "
              f"What counts as a good source: {criteria} "
              "Score 9-10 if it almost certainly is such a source, 5-8 if it may be, 0-4 for news, legislation "
              "text, home pages, off-topic pages, or content by lawyers/forums/commercial sites. Reason in one sentence.")

    def score(x: dict) -> dict:
        user = f"URL: {x['url']}\nTitle: {x['title']}\nSnippet: {x['content'][:600]}"
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        key = hashlib.sha256(json.dumps([model, msgs], ensure_ascii=False).encode()).hexdigest()
        if key in cache:
            return cache[key]
        body = {"model": model, "messages": msgs, "temperature": 0, "max_tokens": 400,
                "response_format": {"type": "json_schema", "json_schema": {"name": "triage", "schema": schema}},
                "chat_template_kwargs": {"enable_thinking": False}}
        for _ in range(3):
            try:
                req = urllib.request.Request(url.rstrip("/") + "/chat/completions", json.dumps(body).encode(),
                                             {"Content-Type": "application/json"})
                out = json.loads(json.load(urllib.request.urlopen(req, timeout=180))["choices"][0]["message"]["content"])
                cache[key] = out
                fh.write(json.dumps({"key": key, "out": out}, ensure_ascii=False) + "\n")
                fh.flush()
                return out
            except Exception as e:  # noqa: BLE001
                print(f"  ! LLM error: {str(e)[:120]}", file=sys.stderr)
        return {"type": "", "relevant": False, "score": -1, "reason": "LLM error"}
    return score, fh


def write_xlsx(rows: list[dict], path: Path):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
    except ImportError:
        print("openpyxl not installed: skipped XLSX", file=sys.stderr)
        return None
    wb = Workbook()
    ws = wb.active
    ws.title = "Candidates"
    cols = [("score", 7), ("type", 26), ("relevant", 8), ("already_known", 9), ("host", 28), ("title", 50),
            ("url", 50), ("snippet", 60), ("reason", 50), ("queries", 40), ("review (add/drop)", 12)]
    for i, (h, w) in enumerate(cols, 1):
        c = ws.cell(1, i, h)
        c.font = Font(bold=True)
        ws.column_dimensions[c.column_letter].width = w
    for n, r in enumerate(rows, 2):
        vals = [r.get("score", ""), r.get("type", ""), r.get("relevant", ""), r["already_known"], r["host"],
                r["title"], r["url"], r["content"][:1000], r.get("reason", ""), " || ".join(r["queries"])[:500], ""]
        for i, v in enumerate(vals, 1):
            ws.cell(n, i, v).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(n, 7).hyperlink = r["url"]
        ws.cell(n, 11).fill = PatternFill("solid", fgColor="FFF2CC")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:K{len(rows) + 1}"
    dm = wb.create_sheet("Domains")
    agg = {}
    for r in rows:
        a = agg.setdefault(r["host"], {"n": 0, "high": 0, "max": -1, "types": set()})
        a["n"] += 1
        s = r.get("score", -1) if isinstance(r.get("score"), int) else -1
        a["max"] = max(a["max"], s)
        if s >= 7:
            a["high"] += 1
            a["types"].add(r.get("type", ""))
    for i, h in enumerate(["host", "urls", "urls score>=7", "max score", "types (score>=7)"], 1):
        dm.cell(1, i, h).font = Font(bold=True)
    for n, (h, a) in enumerate(sorted(agg.items(), key=lambda kv: (-kv[1]["high"], -kv[1]["max"])), 2):
        for i, v in enumerate([h, a["n"], a["high"], a["max"], "; ".join(sorted(a["types"]))], 1):
            dm.cell(n, i, v)
    dm.column_dimensions["A"].width, dm.column_dimensions["E"].width = 36, 60
    wb.save(path)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--known", type=Path)
    ap.add_argument("--max", type=int, help="only the first N queries (trial run)")
    ap.add_argument("--llm-url")
    ap.add_argument("--llm-model")
    ap.add_argument("--criteria", default="pages or documents that match the user's target content, authored "
                                          "or answered by an official body")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    plan = load_plan(a.plan)
    a.out.mkdir(parents=True, exist_ok=True)
    known = set()
    if a.known and a.known.exists():
        known = {u.strip().split("#")[0] for u in a.known.read_text("utf-8").splitlines() if u.strip()}
    qs = expand(plan)[:a.max]
    found: dict[str, dict] = {}
    raw = 0
    for k, q in enumerate(qs, 1):
        for page in range(1, int(plan.get("pages", 1)) + 1):
            res = search(plan, q, page)
            raw += len(res)
            for x in res:
                u = (x.get("url") or "").split("#")[0]
                if not u.startswith("http") or not allowed(u, plan.get("allowed_domains", [])):
                    continue
                if u in found:
                    found[u]["queries"].append(q)
                else:
                    found[u] = {"url": u, "host": urllib.parse.urlparse(u).hostname, "title": x.get("title", ""),
                                "content": x.get("content", ""), "engines": x.get("engines", []),
                                "queries": [q], "already_known": u in known}
            time.sleep(float(plan.get("delay_seconds", 8)))
        print(f"[{k}/{len(qs)}] {q} -> {len(found)} allowed URLs", flush=True)
    rows = list(found.values())
    if a.llm_url and a.llm_model:
        score, fh = llm_scorer(a.llm_url, a.llm_model, a.criteria, a.out / "llm_cache.jsonl")
        with ThreadPoolExecutor(a.workers) as ex:
            for r, o in zip(rows, ex.map(score, rows)):
                r.update(o)
        fh.close()
        rows.sort(key=lambda r: (-r.get("score", -1), r["url"]))
    with open(a.out / "candidates.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    x = write_xlsx(rows, a.out / "candidates.xlsx")
    print(json.dumps({"queries": len(qs), "raw_results": raw, "allowed_urls": len(rows),
                      "new_score_ge_7": sum(1 for r in rows if r.get("score", -1) >= 7 and not r["already_known"]),
                      "jsonl": str(a.out / "candidates.jsonl"), "xlsx": str(x) if x else None}, ensure_ascii=False))


if __name__ == "__main__":
    main()
