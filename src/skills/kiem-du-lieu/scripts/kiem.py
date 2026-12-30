#!/usr/bin/env python3
"""Kiểm một file bảng (.xlsx, .csv, .jsonl). Chỉ đọc; mặc định chỉ in số đếm và số dòng, không in nội dung.

    kiem.py FILE [--trang SHEET] [--bat-buoc "A,B"] [--khoa "A"] [--stt STT] [--nhom "C"] [--truoc FILE_CU] [--mau N]

Số dòng in ra là số dòng trong file (dòng 1 là tiêu đề, trừ .jsonl).
"""
import argparse
import csv
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

EXCEL_MAX = 32767  # số ký tự tối đa của một ô Excel: chạm mốc này là bị cắt
SIGNS = {
    "ký tự hỏng (lỗi font / mã hoá)": re.compile("\ufffd|Ã[\u00a0-\u00bf]|á»|áº|Ä\u0091"),
    "còn thẻ hoặc mã HTML": re.compile(r"</?(?:p|br|div|span|a|table|tr|td|strong|b|i)\b[^>]*>|&(?:nbsp|amp|lt|gt|quot|#\d+);", re.I),
    "còn mã _x000D_ của Excel": re.compile(r"_x[0-9A-F]{4}_"),
}
PERSONAL = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "giống số điện thoại": re.compile(r"(?<![\d./-])(?:\+84|0)[35789]\d(?:[ .]?\d){7}(?![\d/])"),
    "giống số CCCD": re.compile(r"(?<!\d)0\d{11}(?!\d)"),
}


def text(value):
    return "" if value is None else str(value).strip()


def folded(value):
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFC", text(value)).lower()).strip()


def load(path, sheet=None):
    """(tên cột, [(số dòng, {cột: giá trị})])"""
    kind = path.suffix.lower()
    if kind == ".jsonl":
        rows = [(n, json.loads(line)) for n, line in enumerate(path.open(encoding="utf-8"), 1) if line.strip()]
        return list(dict.fromkeys(k for _, r in rows for k in r)), rows
    if kind == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            table = [(n, row) for n, row in enumerate(csv.reader(handle), 1)]
    elif kind == ".xlsx":
        try:
            import openpyxl
        except ImportError:
            sys.exit("Python này không có openpyxl; dùng .venv/bin/python của dự án.")
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        if sheet and sheet not in book.sheetnames:
            sys.exit(f"Không có trang «{sheet}»; các trang: {', '.join(book.sheetnames)}")
        ws = book[sheet] if sheet else book.worksheets[0]
        if len(book.sheetnames) > 1:
            print(f"Các trang: {', '.join(book.sheetnames)}; đang kiểm «{ws.title}»")
        table = [(n, row) for n, row in enumerate(ws.iter_rows(values_only=True), 1)]
    else:
        sys.exit(f"Chưa hỗ trợ {kind}: chỉ .xlsx, .csv, .jsonl")
    if not table:
        sys.exit("File trống.")
    names = [text(c) or f"(cột {i})" for i, c in enumerate(table[0][1], 1)]
    if twice := [n for n, k in Counter(names).items() if k > 1]:
        sys.exit(f"Tên cột bị trùng: {', '.join(twice)}")
    rows = [(n, dict(zip(names, row))) for n, row in table[1:] if any(text(c) for c in row)]
    return names, rows


def places(numbers, limit=12):
    more = f" … (+{len(numbers) - limit})" if len(numbers) > limit else ""
    return ", ".join(map(str, numbers[:limit])) + more


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--trang")
    ap.add_argument("--bat-buoc", default="", help="cột không được trống, cách nhau bằng dấu phẩy")
    ap.add_argument("--khoa", default="", help="cột nhận ra dòng trùng, cách nhau bằng dấu phẩy")
    ap.add_argument("--stt", help="cột số thứ tự")
    ap.add_argument("--nhom", help="cột để thống kê")
    ap.add_argument("--truoc", type=Path, help="bản cũ để so dòng thêm / bớt (cần --khoa)")
    ap.add_argument("--mau", type=int, default=0, help="in N dòng ngẫu nhiên (có nội dung)")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()

    names, rows = load(a.file, a.trang)
    need = [c.strip() for c in a.bat_buoc.split(",") if c.strip()]
    key = [c.strip() for c in a.khoa.split(",") if c.strip()]
    for column in [*need, *key, *filter(None, [a.stt, a.nhom])]:
        if column not in names:
            sys.exit(f"Không có cột «{column}»; các cột: {', '.join(names)}")
    if a.truoc and not key:
        sys.exit("--truoc cần --khoa")
    problems = 0

    print(f"{a.file.name}: {len(rows)} dòng dữ liệu, {len(names)} cột\n\nCột | trống | độ dài ngắn nhất / giữa / dài nhất")
    for c in names:
        sizes = sorted(len(text(r.get(c))) for _, r in rows if text(r.get(c)))
        shape = f"{sizes[0]} / {sizes[len(sizes) // 2]} / {sizes[-1]}" if sizes else "-"
        print(f"  {c} | {len(rows) - len(sizes)} | {shape}")

    print("\nVấn đề")

    def report(label, numbers):
        nonlocal problems
        if numbers:
            problems += 1
            print(f"  ! {label}: {len(numbers)} dòng — {places(numbers)}")

    for c in need:
        report(f"trống «{c}»", [n for n, r in rows if not text(r.get(c))])
    if key:
        first, again, empty = {}, [], []
        for n, r in rows:
            k = tuple(folded(r.get(c)) for c in key)
            if not any(k):
                empty.append(n)
            elif k in first:
                again.append(n)
            else:
                first[k] = n
        report(f"trùng «{', '.join(key)}» với dòng trước (bỏ qua hoa thường, dấu câu)", again)
        report("khoá trống, không so trùng được", empty)
    if a.stt:
        got = [(n, text(r.get(a.stt)).removesuffix(".0")) for n, r in rows]
        report("số thứ tự không liên tục 1, 2, 3…", [n for i, (n, v) in enumerate(got, 1) if v != str(i)])
    report("ô chạm giới hạn 32.767 ký tự của Excel, có thể bị cắt",
           [n for n, r in rows if any(len(text(v)) >= EXCEL_MAX for v in r.values())])
    for label, pattern in SIGNS.items():
        report(label, [n for n, r in rows if any(pattern.search(text(v)) for v in r.values())])
    for label, pattern in PERSONAL.items():
        report(f"có {label} (cần xem lại)", [n for n, r in rows if any(pattern.search(text(v)) for v in r.values())])
    if not problems:
        print("  không thấy vấn đề nào trong các mục đã kiểm")

    if a.nhom:
        print(f"\nTheo «{a.nhom}»")
        for value, count in sorted(Counter(text(r.get(a.nhom)) or "(trống)" for _, r in rows).items(), key=lambda x: (-x[1], x[0])):
            print(f"  {value}: {count} ({100 * count / len(rows):.1f} %)")
    if a.truoc:
        old = Counter(tuple(folded(r.get(c)) for c in key) for _, r in load(a.truoc, a.trang)[1])
        new = Counter(tuple(folded(r.get(c)) for c in key) for _, r in rows)
        gone, added = sum((old - new).values()), sum((new - old).values())
        print(f"\nSo với {a.truoc.name}: trước {sum(old.values())} − bỏ {gone} + thêm {added} = sau {sum(new.values())}")
    if a.mau:
        print(f"\nMẫu {min(a.mau, len(rows))} dòng (seed {a.seed})")
        for n, r in sorted(random.Random(a.seed).sample(rows, min(a.mau, len(rows))), key=lambda x: x[0]):
            print(f"--- dòng {n}")
            for c in names:
                if text(r.get(c)):
                    print(f"  {c}: {text(r[c])[:400]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
