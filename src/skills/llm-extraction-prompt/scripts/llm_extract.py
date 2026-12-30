"""Reusable pieces for LLM extraction with verification (OpenAI-compatible endpoint, e.g. vLLM + Qwen).

Copy this file into a project or import it. No dependency besides `requests`.

    from llm_extract import LLM, khop_nguyen_van, cat_theo_moc, kiem_ngay, chu_co_trong, so_co_trong
    llm = LLM("http://127.0.0.1:2027/v1", "qwen4:35ba3b", cache="out/llm_cache.jsonl")
    out = llm.ask("trich-v1", [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}], SCHEMA)

    python llm_extract.py --selftest      # checks the verifiers offline
"""
import difflib
import hashlib
import json
import re
import sys
import threading
import unicodedata
from pathlib import Path

import requests


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def _cmp(s: str) -> str:
    s = nfc(s).lower()
    s = re.sub(r"[“”\"'«»]", "", s)
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ client
class LLM:
    """JSON-schema calls with a cache keyed by (version, model, messages). Bump `version` when the prompt changes."""

    def __init__(self, base_url: str, model: str, cache: str | Path, max_tokens: int = 2000, timeout: int = 180,
                 thinking: bool = False):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.max_tokens, self.timeout, self.thinking = model, max_tokens, timeout, thinking
        self.cache_path = Path(cache)
        self.cache = {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text("utf-8").splitlines():
                if line.strip():
                    d = json.loads(line)
                    self.cache[d["key"]] = d["out"]
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(self.cache_path, "a", encoding="utf-8")
        self._lock = threading.Lock()
        self.s = requests.Session()

    def ask(self, version: str, messages: list, schema: dict, name: str = "out", retries: int = 3) -> dict | None:
        key = hashlib.sha256(json.dumps([version, self.model, messages], ensure_ascii=False).encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        body = {"model": self.model, "messages": messages, "temperature": 0, "max_tokens": self.max_tokens,
                "response_format": {"type": "json_schema", "json_schema": {"name": name, "schema": schema}},
                "chat_template_kwargs": {"enable_thinking": self.thinking}}
        for _ in range(retries):
            try:
                r = self.s.post(self.url, json=body, timeout=self.timeout)
                r.raise_for_status()
                out = json.loads(r.json()["choices"][0]["message"]["content"])
                break
            except (requests.RequestException, KeyError, ValueError):
                out = None
        if out is not None:
            with self._lock:
                self.cache[key] = out
                self._fh.write(json.dumps({"key": key, "out": out}, ensure_ascii=False) + "\n")
                self._fh.flush()
        return out

    def close(self):
        self._fh.close()


# ------------------------------------------------------------------ verifiers
def khop_nguyen_van(val: str, text: str, nguong: float = 0.9) -> str:
    """Return val if it is a quote of text; else the closest 1-3 consecutive sentences with ratio >= nguong; else ""."""
    if not val:
        return ""
    if _cmp(val) in _cmp(text):
        return val
    cau = [c.strip() for c in re.split(r"(?<=[.;:!?])\s+|\n+", text) if len(c.strip()) > 20]
    best, score, nv = "", 0.0, _cmp(val)
    for i in range(len(cau)):
        for j in (1, 2, 3):
            cand = " ".join(cau[i:i + j])
            r = difflib.SequenceMatcher(None, nv, _cmp(cand), autojunk=False).ratio()
            if r > score:
                best, score = cand, r
    return best if score >= nguong else ""


def _khung(s: str):
    keep, idx = [], []
    for k, ch in enumerate(nfc(s)):
        if ch.isalnum():
            keep.append(ch.lower())
            idx.append(k)
    return "".join(keep), idx


def cat_theo_moc(text: str, dau: str, cuoi: str, start: int = 0, het_cau: bool = True):
    """Cut text from anchor `dau` to the end of anchor `cuoi` (matching ignores case, spaces, punctuation; falls back
    to the first/last 6 words). het_cau: extend to the end of the sentence if the anchor stopped mid-sentence.
    Returns (span, end position) cut from the ORIGINAL text, or None."""
    k_text, idx = _khung(text)
    k_start = next((n for n, x in enumerate(idx) if x >= start), len(idx))

    def find(sub, frm, tail):
        for cand in (sub, " ".join(sub.split()[-6:] if tail else sub.split()[:6])):
            k_sub, _ = _khung(cand)
            if len(k_sub) >= 12:
                pos = k_text.find(k_sub, frm)
                if pos >= 0:
                    return pos, len(k_sub)
        return -1, 0
    i, _ = find(dau, k_start, False)
    if i < 0:
        return None
    j, n = find(cuoi, i, True)
    if j < 0:
        return None
    a, b = idx[i], idx[j + n - 1] + 1
    while b < len(text) and text[b] in ".;:?!”\")»…":
        b += 1
    if het_cau and not text[a:b].rstrip().endswith((".", "?", "!", "…", "”", "\"")):
        m = re.compile(r"[.?!…]+[”\"»)]*(?=\s|$)").search(text, b)
        b = m.end() if m and m.end() - b <= 400 else len(text) if len(text) - b <= 400 else b
    return text[a:b].strip(), b


def chuan_ngay(s: str) -> str:
    """'5/3/2023' -> '05/03/2023'; keeps 'mm/yyyy', 'yyyy'; invalid -> ''."""
    p = re.findall(r"\d+", s or "")
    try:
        if len(p) >= 3:
            d, m, y = int(p[0]), int(p[1]), int(p[2])
            return f"{d:02d}/{m:02d}/{y}" if 1 <= d <= 31 and 1 <= m <= 12 and 1900 <= y <= 2100 else ""
        if len(p) == 2:
            m, y = int(p[0]), int(p[1])
            return f"{m:02d}/{y}" if 1 <= m <= 12 and 1900 <= y <= 2100 else ""
        if len(p) == 1 and 1900 <= int(p[0]) <= 2100:
            return p[0]
    except ValueError:
        pass
    return ""


def kiem_ngay(o: dict | None, text: str) -> str:
    """{'ngay', 'trich'} from the LLM: accept only if the snippet is in text and contains every number of the date."""
    if not o:
        return ""
    ngay = chuan_ngay(o.get("ngay", ""))
    trich = (o.get("trich") or "").strip()
    if not ngay or len(trich) < 4 or _cmp(trich) not in _cmp(text):
        return ""
    so = [int(x) for x in re.findall(r"\d+", trich)]
    return ngay if all(int(x) in so for x in ngay.split("/")) else ""


def tu(s: str) -> list[str]:
    return re.sub(r"[\W_]+", " ", nfc(s)).lower().split()


def chu_co_trong(val: str, text: str) -> list[str]:
    """Words of val that do NOT occur in text (empty list = every word is in the source)."""
    co = set(tu(text))
    return [w for w in tu(val) if w not in co]


def so_co_trong(val: str, text: str) -> bool:
    """Every number in val also occurs in text (for generated sentences)."""
    return set(re.findall(r"\d+", val)) <= set(re.findall(r"\d+", text))


def _selftest():
    t = "Tôi bị bắt vì đánh bạc 2 triệu đồng ngày 5/3/2023. Hành vi đó sẽ bị xử lý như thế nào? Xin cảm ơn."
    assert cat_theo_moc(t, "Tôi bị bắt vì đánh bạc 2 triệu", "Hành vi đó sẽ bị xử lý như")[0].endswith("thế nào?")
    assert khop_nguyen_van("hành vi đó sẽ bị xử lý như thế nào?", t)
    assert khop_nguyen_van("hành vi đó bị phạt tù 5 năm", t) == ""
    assert kiem_ngay({"ngay": "05/03/2023", "trich": "ngày 5/3/2023"}, t) == "05/03/2023"
    assert kiem_ngay({"ngay": "06/03/2023", "trich": "ngày 5/3/2023"}, t) == ""
    assert chu_co_trong("Hành vi đánh bạc trái phép", t) == ["trái", "phép"]
    assert so_co_trong("Đánh bạc 2 triệu có bị xử lý?", t) and not so_co_trong("Đánh bạc 7 triệu?", t)
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
