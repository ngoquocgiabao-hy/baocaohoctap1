#!/usr/bin/env python3
"""Dựng dữ liệu từ vựng HSK 3.0 (chuẩn 2021 + đề cương 2025) kèm nghĩa Việt và âm Hán Việt.

Nguồn (tải về thư mục DATA_DIR trước khi chạy):
  complete.min.json  — github.com/drkameleon/complete-hsk-vocabulary (MIT)
  CVDICT.u8          — github.com/ph0ngp/CVDICT (CC BY-SA 4.0)
  hanviet.csv        — github.com/ph0ngp/hanviet-pinyin-wordlist (MIT)

Cách chạy:  python3 build_data.py <DATA_DIR> <OUT_JSON>
"""
import ast, csv, json, re, sys, unicodedata
from collections import defaultdict

DATA, OUT = sys.argv[1], sys.argv[2]

# ---------- Âm Hán Việt theo (chữ phồn thể, pinyin số) ----------
HV = defaultdict(dict)          # char -> {pinyin: [hv,...]}
with open(f"{DATA}/hanviet.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try:
            vals = ast.literal_eval(row["hanviet"])
        except Exception:
            vals = [row["hanviet"]]
        HV[row["char"]][row["pinyin"].lower()] = vals

def norm_py(p):
    p = p.lower().replace("ü", "u:").replace("v", "u:")
    return p

def hv_char(ch, py):
    """Âm Hán Việt của một chữ phồn thể ứng với 1 âm tiết pinyin số."""
    if ch not in HV:
        return None
    m = HV[ch]
    py = norm_py(py) if py else ""
    cands = [py]
    if py.endswith("5"):                         # khinh thanh: thử các thanh khác
        cands += [py[:-1] + t for t in "12345"]
    for c in cands + ["*"]:
        if m.get(c):
            return m[c][0]
    for v in m.values():
        if v:
            return v[0]
    return None

def is_han(ch):
    return "CJK" in unicodedata.name(ch, "")

def hanviet(trad, numeric, simp=""):
    sylls = numeric.split()
    # bỏ âm "r5" của nhi hoá khi chữ 兒 không đứng riêng
    chars = list(trad)
    alt = list(simp) if len(simp) == len(trad) else [""] * len(chars)
    out, si = [], 0
    for ch, sc in zip(chars, alt):
        if not is_han(ch):
            out.append(ch); continue
        py = sylls[si] if si < len(sylls) else ""
        si += 1
        out.append(hv_char(ch, py) or (sc and hv_char(sc, py)) or "?")
    s = " ".join(out)
    return re.sub(r"\s+", " ", s).strip()

# ---------- CVDICT ----------
CV = defaultdict(list)          # (simp, pinyin_norm_nospace) -> [defs]
CV_S = defaultdict(list)        # simp -> [(pinyin, defs)]
line_re = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] /(.*)/\s*$")
with open(f"{DATA}/CVDICT.u8", encoding="utf-8") as f:
    for line in f:
        if line.startswith("#"):
            continue
        m = line_re.match(line)
        if not m:
            continue
        trad, simp, py, defs = m.groups()
        key = (simp, norm_py(py).replace(" ", ""))
        CV[key].append((trad, py, defs.split("/")))
        CV_S[simp].append((py, defs.split("/")))

xref1 = re.compile(r"([^\s\[\]/|,;()]+)\|([^\s\[\]/|,;()]+)\[([^\]]+)\]")
xref2 = re.compile(r"([^\s\[\]/|,;()]+)\[([^\]]+)\]")
VARIANT = re.compile(r"^(biến thể|dạng cổ|cách viết|xem |họ |viết tắt của)", re.I)

def clean_vi(defs, limit=150):
    out, cls = [], []
    for d in defs:
        d = d.strip()
        if not d:
            continue
        if d.startswith("LT:"):
            for c in d[3:].split(","):
                c = c.split("[")[0]
                cls.append(c.split("|")[-1])
            continue
        d = xref1.sub(lambda m: m.group(2), d)
        d = xref2.sub(lambda m: m.group(1), d)
        if d.startswith("cũng đọc là") or d.startswith("cũng viết là"):
            continue
        out.append(d)
    # ưu tiên nghĩa chính, đẩy "biến thể/họ ..." xuống cuối
    main = [d for d in out if not VARIANT.match(d)] or out
    res = ""
    for d in main:
        nxt = (res + "; " + d) if res else d
        if len(nxt) > limit and res:
            break
        res = nxt
    return res, cls

def clean_en(ms, limit=90):
    res = ""
    for d in ms:
        if re.match(r"^(old |unofficial |archaic )?variant of|^surname ", d):
            continue
        d = re.sub(r"\s*\(abbr\. (?:for|of) [^)]*\)", "", d).strip()
        if not d or re.search(r"abbr\. (?:for|of)|^Taiwan pr\.", d):
            continue
        nxt = (res + "; " + d) if res else d
        if len(nxt) > limit and res:
            break
        res = nxt
    return res or (ms[0] if ms else "")

BAD_MEANING = re.compile(r"(old |unofficial |archaic |Japanese |erroneous )?variant of|^surname |^see |\(archaic\)|^archaic|mythical|grain that has begun to ripen|^\(classical\)|^used in ", re.I)

def keep_forms(forms):
    """Gộp các dạng theo pinyin; bỏ nghĩa 'biến thể/họ/cổ'; trả về list nhóm."""
    groups = {}
    for f in forms:
        num = f["i"]["n"]
        key = num.lower()
        good = [m for m in f["m"] if not BAD_MEANING.search(m)]
        g = groups.setdefault(key, {"num": num.lower() if num[:1].isupper() else num, "y": f["i"]["y"],
                                    "m": [], "c": [], "t": [], "proper": num[:1].isupper(), "allbad": True})
        if not num[:1].isupper():
            g["proper"] = False; g["y"] = f["i"]["y"]
        if good:
            g["allbad"] = False
            g["m"] += [m for m in good if m not in g["m"]]
            if f["t"] not in g["t"]: g["t"].append(f["t"])
        g["c"] += [c for c in (f.get("c") or []) if c not in g["c"]]
    gs = list(groups.values())
    for g in gs:
        if not g["t"]:
            g["t"] = [f["t"] for f in forms if f["i"]["n"].lower() == g["num"].lower()][:1]
            g["m"] = [m for f in forms if f["i"]["n"].lower() == g["num"].lower() for m in f["m"]]
    good = [g for g in gs if not g["allbad"] and not g["proper"]]
    if not good:
        good = [g for g in gs if not g["allbad"]] or gs
    return good[:3]

def pretty_py(y):
    # gộp âm nhi hoá: "wán r" -> "wánr"
    y = re.sub(r"\s+r\b", "r", y)
    return y

def lvl(e, p):
    ns = [int(l[1]) for l in e["l"] if l[0] == p]
    return min(ns) if ns else 0

# Nghĩa bổ sung tay cho các cụm CVDICT không có
VI_FIX = {
    "车上": "trên xe", "放到": "đặt vào, để vào (chỗ nào)", "能不能": "có thể hay không; được không",
    "一番": "một phen, một lượt; một hồi", "眼里": "trong mắt; trong cách nhìn của ai", "这时候": "lúc này, khi ấy",
    "城里": "trong thành phố, trong thành", "致力于": "dốc sức vào, tận tâm với", "怀着": "mang (trong lòng), ôm (hy vọng, tình cảm…)",
    "送到": "đưa đến, gửi tới", "飞往": "bay đến, bay tới", "不肯": "không chịu, không muốn",
    "不如说": "chẳng bằng nói, nói đúng hơn là", "很难说": "khó nói, khó mà biết được", "趁着": "nhân lúc, thừa dịp",
    "不予": "không (cho, chấp nhận…) — 不予理睬: không thèm để ý", "公益性": "tính công ích", "定为": "xác định là, quy định là",
    "不难": "không khó", "不利于": "không có lợi cho, bất lợi cho", "不一会儿": "chẳng mấy chốc, một lát sau",
    "不太": "không… lắm", "指着": "chỉ vào, trỏ vào", "有劲儿": "có sức, khỏe; thú vị, hăng say",
    "着眼于": "nhắm vào, chú trọng vào", "见过": "đã từng gặp, đã từng thấy", "说起来": "nói ra thì, nhắc đến",
    "难以想象": "khó mà tưởng tượng được",
}

d = json.load(open(f"{DATA}/complete.min.json", encoding="utf-8"))
notes, miss_vi = [], 0
for e in d:
    t, n = lvl(e, "t"), lvl(e, "n")
    if not t and not n:
        continue
    s = e["s"]
    forms = keep_forms(e["f"])
    pys, vis, ens, hvs, cls_all, trads = [], [], [], [], [], []
    for g in forms:
        num = g["num"]
        key = (s, norm_py(num).replace(" ", ""))
        vi, cls = "", []
        if key in CV:
            ents = CV[key]
            pref = [x for x in ents if x[0] in g["t"]] or ents
            defs = []
            for _, _, ds in pref:
                defs += ds
            vi, cls = clean_vi(defs, 150 if len(forms) == 1 else 90)
        pys.append(pretty_py(g["y"]))
        vis.append(vi)
        ens.append(clean_en(g["m"], 90 if len(forms) == 1 else 60))
        hvs.append(hanviet(g["t"][0], num, s))
        cls_all += [c for c in g["c"] + cls if c not in cls_all]
        for tc in g["t"]:
            if tc not in trads:
                trads.append(tc)
    if not any(vis) and s in CV_S:            # khớp lỏng theo chữ giản thể
        defs = []
        for _, ds in CV_S[s][:2]:
            defs += ds
        vis[0], _ = clean_vi(defs)
    for k, v in enumerate(vis):                # "biến thể er hoá của X" → thêm nghĩa của X
        m = re.match(r"^biến thể (er|nhi) ho[áa] của (\S+)", v or "")
        if m and m.group(2) in CV_S:
            base, _ = clean_vi(CV_S[m.group(2)][0][1], 110)
            vis[k] = base + " (dạng nhi hoá)"
    if not any(vis) and s in VI_FIX:
        vis[0] = VI_FIX[s]
    if not any(vis):
        miss_vi += 1
    multi = len(forms) > 1
    if multi:
        vi_txt = " ‖ ".join(f"{p}: {v}" for p, v in zip(pys, vis) if v)
        en_txt = " ‖ ".join(f"{p}: {v}" for p, v in zip(pys, ens) if v)
    else:
        vi_txt, en_txt = vis[0], ens[0]
    hv = " / ".join(dict.fromkeys(hvs))
    trad = "/".join(x for x in trads if x != s)
    notes.append([
        s, " / ".join(pys), hv, vi_txt, en_txt,
        "、".join(cls_all[:3]), ",".join(e.get("p") or []),
        t, n, e.get("q") or 99999, trad,
    ])

notes.sort(key=lambda x: (x[9], x[0]))
json.dump(notes, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("notes", len(notes), "thiếu nghĩa Việt", miss_vi)
