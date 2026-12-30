#!/usr/bin/env python3
"""Đọc chuyen_de_*.txt → topics.json, tự sinh âm Hán Việt, kiểm tra pinyin với pypinyin.
Mỗi dòng: Hán tự|pinyin|nghĩa|ghi chú|câu ví dụ|dịch ví dụ[|tình huống]
Cách chạy: python3 build_topics.py <DATA_DIR có hanviet.csv> <OUT_JSON> [--check]
"""
import glob, json, os, re, sys, unicodedata
from pypinyin import pinyin, Style
import opencc

sys.path.insert(0, os.path.dirname(__file__))
HERE = os.path.dirname(os.path.abspath(__file__))
DATA, OUT = sys.argv[1], sys.argv[2]
CHECK = "--check" in sys.argv

# tái dùng bảng Hán Việt của build_data
import csv, ast
from collections import defaultdict
HV = defaultdict(dict)
with open(f"{DATA}/hanviet.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try: vals = ast.literal_eval(row["hanviet"])
        except Exception: vals = [row["hanviet"]]
        HV[row["char"]][row["pinyin"].lower()] = vals
cc = opencc.OpenCC("s2t")

def is_han(ch): return "CJK UNIFIED" in unicodedata.name(ch, "")

TONES = {"ā":("a",1),"á":("a",2),"ǎ":("a",3),"à":("a",4),"ē":("e",1),"é":("e",2),"ě":("e",3),"è":("e",4),
         "ī":("i",1),"í":("i",2),"ǐ":("i",3),"ì":("i",4),"ō":("o",1),"ó":("o",2),"ǒ":("o",3),"ò":("o",4),
         "ū":("u",1),"ú":("u",2),"ǔ":("u",3),"ù":("u",4),"ǖ":("ü",1),"ǘ":("ü",2),"ǚ":("ü",3),"ǜ":("ü",4)}
def to_num(s):
    t, out = 5, ""
    for ch in s.lower():
        if ch in TONES:
            b, t = TONES[ch]; out += b
        else:
            out += ch
    return out.replace("ü", "v") + str(t)

def sylls(py):
    py = re.sub(r"[，,。！？!?；;：:（）()\"“”—\-]+", " ", py)
    out = [to_num(x) for x in py.split()]
    return [x for x in out if re.search(r"[a-zv]", x)]

def hv_char(ch, num):
    t = cc.convert(ch)
    for c in (t, ch):
        m = HV.get(c)
        if not m: continue
        num2 = num.replace("v", "u:")
        for k in [num2, num2[:-1] + "5", "*"] + ([num2[:-1] + x for x in "1234"] if num2.endswith("5") else []):
            if m.get(k): return m[k][0]
        for v in m.values():
            if v: return v[0]
    return None

EXTRA = {"着": "trước"}

def hanviet(word, py):
    base = re.sub(r"（[^）]*）", "", word)
    hans = [c for c in base if is_han(c)]
    mine = sylls(py)
    auto = [p[0] for p in pinyin(hans, style=Style.TONE3, neutral_tone_with_five=True)]
    use = mine if len(mine) == len(hans) else auto
    out, i, inparen, asc = [], 0, False, ""
    for c in word:
        if c.isascii() and c.isalnum():
            asc += c; continue
        if asc: out.append(asc); asc = ""
        if c == "（": inparen = True; out.append("("); continue
        if c == "）": inparen = False; out.append(")"); continue
        if is_han(c):
            if inparen:
                num = pinyin(c, style=Style.TONE3, neutral_tone_with_five=True)[0][0]
            else:
                num = use[i] if i < len(use) else ""; i += 1
            out.append(hv_char(c, num) or EXTRA.get(c, "?"))
        elif c in "，,": out.append(",")
        elif c == "—":
            if not out or out[-1] != "—": out.append("—")
    if asc: out.append(asc)
    s = " ".join(out)
    s = re.sub(r"\s+,", ",", s).replace("( ", "(").replace(" )", ")")
    return s

decks, cur, problems = [], None, []
for path in sorted(glob.glob(os.path.join(HERE, "chuyen_de_*.txt")),
                  key=lambda p: int(re.search(r"chuyen_de_(\d+)", p).group(1))):
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if not ln.strip() or ln.startswith("#"): continue
        if ln.startswith("@"):
            i, name, desc = ln[1:].split("|", 2)
            cur = {"id": i, "name": name, "desc": desc, "notes": []}
            decks.append(cur); continue
        f = ln.split("|")
        if len(f) not in (6, 7):
            problems.append(("cột", len(f), ln)); continue
        f = [x.strip() for x in f] + [""] * (7 - len(f))
        w, py, vi, note, exz, exv, ctx = f
        hv = hanviet(w, py)
        cur["notes"].append([w, py, hv, vi, note, exz, exv, ctx])
        if CHECK:
            base = re.sub(r"（[^）]*）", "", w)
            hans = [c for c in base if is_han(c)]
            mine = sylls(py)
            auto = [p[0] for p in pinyin(hans, style=Style.TONE3, neutral_tone_with_five=True)]
            if len(mine) != len(hans):
                problems.append(("số âm", w, py))
            else:
                diff = [(h, a, b) for h, a, b in zip(hans, mine, auto) if a != b]
                if diff: problems.append(("khác", w, py, diff))
json.dump(decks, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("bộ", len(decks), "mục", sum(len(d["notes"]) for d in decks))
for p in problems: print(*p)
