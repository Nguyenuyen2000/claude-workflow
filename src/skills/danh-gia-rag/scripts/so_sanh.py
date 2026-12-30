#!/usr/bin/env python3
"""So hai lần chấm trên cùng bộ câu hỏi, theo từng câu.

    so_sanh.py CU.jsonl MOI.jsonl --chi-so recall10 [--id id] [--nhom linh_vuc] [--so-cau-xau 10]

Mỗi dòng JSONL là một câu: {"id": ..., "recall10": 0.5, "linh_vuc": "..."}; chỉ số càng cao càng tốt, đúng / sai ghi 1 / 0.
Khoảng tin cậy 95 %: bootstrap ghép cặp (lấy lại mẫu các câu nhiều lần để biết chênh lệch dao động tới đâu).
"""
import argparse
import json
import random
import sys
from collections import defaultdict


def load(path, key, metric):
    out = {}
    with open(path, encoding="utf-8") as handle:
        for n, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if key not in row or row[key] in out:
                sys.exit(f"{path} dòng {n}: thiếu hoặc trùng «{key}»")
            if not isinstance(row.get(metric), (int, float)):
                sys.exit(f"{path} dòng {n}: «{metric}» không phải số (câu lỗi phải ghi điểm 0, không bỏ trống)")
            out[row[key]] = row
    if not out:
        sys.exit(f"{path}: không có câu nào")
    return out


def interval(diffs, rounds, seed):
    rng, n = random.Random(seed), len(diffs)
    means = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(rounds))
    return means[int(0.025 * rounds)], means[min(rounds - 1, int(0.975 * rounds))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cu")
    ap.add_argument("moi")
    ap.add_argument("--chi-so", required=True)
    ap.add_argument("--id", default="id")
    ap.add_argument("--nhom")
    ap.add_argument("--so-cau-xau", type=int, default=10)
    ap.add_argument("--vong", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()

    old, new = load(a.cu, a.id, a.chi_so), load(a.moi, a.id, a.chi_so)
    if old.keys() != new.keys():
        sys.exit(f"Hai lần chạy khác bộ câu: {len(old.keys() - new.keys())} câu chỉ có ở bản cũ, "
                 f"{len(new.keys() - old.keys())} câu chỉ có ở bản mới. Chấm lại trên cùng bộ rồi so.")

    def line(label, ids):
        x, y = [old[i][a.chi_so] for i in ids], [new[i][a.chi_so] for i in ids]
        diffs = [q - p for p, q in zip(x, y)]
        low, high = interval(diffs, a.vong, a.seed)
        verdict = "tốt hơn" if low > 0 else "kém hơn" if high < 0 else "chưa đủ bằng chứng"
        note = "; ít câu, chỉ tham khảo" if len(ids) < 30 else ""
        print(f"{label} | {len(ids)} | {sum(x) / len(x):.3f} | {sum(y) / len(y):.3f} | {sum(diffs) / len(diffs):+.3f} "
              f"[{low:+.3f}; {high:+.3f}] | {sum(d > 0 for d in diffs)} / {sum(d < 0 for d in diffs)} | {verdict}{note}")

    print(f"Chỉ số: {a.chi_so}\nNhóm | số câu | cũ | mới | chênh lệch [95 %] | câu tăng / giảm | kết luận")
    ids = sorted(old, key=str)
    line("Tất cả", ids)
    if a.nhom:
        groups = defaultdict(list)
        for i in ids:
            groups[str(new[i].get(a.nhom) or "(trống)")].append(i)
        for name, members in sorted(groups.items(), key=lambda g: (-len(g[1]), g[0])):
            line(name, members)
        if len(groups) > 1:
            print("(So nhiều nhóm cùng lúc dễ có nhóm «tốt hơn» do ngẫu nhiên; tin dòng «Tất cả» trước.)")
    worse = sorted((i for i in ids if new[i][a.chi_so] < old[i][a.chi_so]), key=lambda i: new[i][a.chi_so] - old[i][a.chi_so])
    if worse[: a.so_cau_xau]:
        print("Giảm nhiều nhất: " + ", ".join(f"{i} ({old[i][a.chi_so]:g}→{new[i][a.chi_so]:g})" for i in worse[: a.so_cau_xau]))


if __name__ == "__main__":
    main()
