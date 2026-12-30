#!/usr/bin/env python3
"""Check which SearXNG upstream engines return usable results from this machine.
Usage: test_engines.py "query" [--url http://127.0.0.1:8888] [--engines a,b,c]
A usable engine returns >0 results whose URLs are absolute http(s) links (brave, for instance, may return
'/go/v1/...' redirect tokens that cannot be reopened). Queries are spaced 3 s apart."""
import argparse, json, time, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("query")
ap.add_argument("--url", default="http://127.0.0.1:8888")
ap.add_argument("--engines", default="google,bing,duckduckgo,brave,mojeek,startpage,yahoo,qwant,presearch,yandex")
a = ap.parse_args()
for e in a.engines.split(","):
    qs = urllib.parse.urlencode({"q": a.query, "format": "json", "engines": e})
    try:
        d = json.load(urllib.request.urlopen(f"{a.url}/search?{qs}", timeout=40))
    except Exception as ex:  # noqa: BLE001
        print(f"{e:11s} ERROR {ex}"); continue
    res = d.get("results", [])
    good = [r for r in res if urllib.parse.urlparse(r.get("url", "")).netloc]
    errs = [x for x in d.get("unresponsive_engines", []) if x[0] == e]
    verdict = "OK" if good else ("BLOCKED" if errs else "EMPTY/BROKEN")
    print(f"{e:11s} {verdict:12s} results={len(res):3d} usable={len(good):3d} {errs or ''}")
    for r in good[:2]:
        print(f"{'':13s}{r.get('title', '')[:60]} | {r['url'][:90]}")
    time.sleep(3)
print("\nResults can be relevant-looking but off-topic (bing returned unrelated pages in 12/2026): eyeball them.")
