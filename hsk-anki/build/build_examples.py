#!/usr/bin/env python3
"""Gom câu ví dụ và sinh pinyin theo từ cho câu ví dụ.

Cách chạy: python3 build_examples.py <hsk.json> <topics.json> <thư_mục_vd> <OUT_JSON> [DATA_DIR]

DATA_DIR (tùy chọn) chứa hanviet.csv và CVDICT.u8: dùng để nhận ra tên riêng (người, địa danh)
và viết hoa đúng trong pinyin — một tên chỉ được viết hoa khi bản dịch tiếng Việt cũng viết hoa
âm Hán Việt của nó (vd. 河内 → "Hà Nội" → Hénèi), tránh viết hoa nhầm do bộ tách từ gắn nhãn sai.

<thư_mục_vd>/*.tsv: mỗi dòng  từ<TAB>hoàn cảnh<TAB>câu<TAB>dịch[<TAB>âm đọc của từ trong câu]
(dòng sau ghi đè dòng trước cùng từ).

Ra: {"h": {từ: [hoàn cảnh, câu, pinyin, dịch]}, "t": {"bộ|từ": pinyin câu ví dụ chuyên đề},
     "c": {chữ: âm đọc mặc định}, "p": {từ HSK nhiều âm: âm đọc thường gặp},
     "x": {cụm ngoài HSK hay gặp: pinyin đã ghép}}   ← ba bảng cuối để app gợi ý pinyin cho câu người dùng tự thêm
(câu, dịch và tình huống của bộ chuyên đề nằm sẵn trong topics.json; ở đây chỉ thêm pinyin)
"""
import glob
import json
import re
import sys
import os
import unicodedata

from pypinyin import Style, load_phrases_dict, pinyin
from pypinyin.constants import PHRASES_DICT

HAN = re.compile(r"[㐀-鿿]")
PUNCT = {"，": ",", "。": ".", "！": "!", "？": "?", "：": ":", "；": ";", "、": ",", "（": "(", "）": ")",
         "《": "«", "》": "»", "…": "…", "—": "—", "～": "~", "·": "·"}
OPEN_Q, CLOSE_Q = "“‘「", "”’」"


def syllables(py):
    return [s for s in py.split() if s]


def join_word(syls):
    out = ""
    for i, s in enumerate(syls):
        if i and s[:1].lower() in "aoeāáǎàōóǒòēéěè":
            out += "'"
        out += s
    return out


def tone_strip(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


NAME_PREFIX = set("小老阿")
SURNAMES = set("王李张刘陈杨黄赵吴周徐孙马朱胡郭何林罗高郑梁谢宋唐许韩冯邓曹彭曾萧田董潘袁蔡蒋余于杜叶程魏苏吕丁"
               "任卢姚沈钟姜崔谭陆范汪廖石金韦贾夏付方邹熊白孟秦邱侯江尹薛闫段雷龙黎史陶贺毛郝顾龚邵万钱戴严欧莫"
               "孔向常汤康易乔赖文施洪辛柯庄阮武吕")
SPLIT_HEAD = set("我你他她它您很太最更挺真都也还就才再又往在把被给跟从对向别")
MEASURE = set("个件本篇张条位家份只双套辆台把杯瓶碗次遍种部首座棵片块节场封层盏批颗支间")
PARTICLE = {("地", "uv"): "de", ("得", "ud"): "de", ("的", "uj"): "de", ("着", "uz"): "zhe", ("了", "ul"): "le",
            ("过", "ug"): "guo"}
NUMERAL = set("一二三四五六七八九十百千万两几半每第零〇0123456789")
# pypinyin đọc sai trong vài cụm hay gặp
load_phrases_dict({"长时间": [["cháng"], ["shí"], ["jiān"]], "很长时间": [["hěn"], ["cháng"], ["shí"], ["jiān"]]})
DEMONSTR = {"这个", "那个", "哪个", "这么", "那么", "这样", "那样", "这儿", "那儿", "哪儿", "这里", "那里", "哪里",
            "这些", "那些", "哪些", "这边", "那边", "哪边", "每天", "每年", "各种", "各位", "本来", "本人"}
CALENDAR = re.compile(r"(?:周|星期|礼拜)[一二三四五六日天末]|[一二三四五六七八九十]+月(?:份)?|[大小]雪")
TONE_MARK = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def num2mark(syl):
    """Shang4 → Shàng (giữ chữ hoa)."""
    m = re.fullmatch(r"([A-Za-zü:]+)([1-5])", syl.replace("u:", "ü").replace("U:", "Ü"))
    if not m:
        return syl
    base, t = m.group(1), int(m.group(2))
    if t == 5:
        return base
    low = base.lower()
    if "a" in low: k = low.index("a")
    elif "e" in low: k = low.index("e")
    elif "ou" in low: k = low.index("o")
    else:
        k = max(i for i, c in enumerate(low) if c in "aeiouü")
    ch = TONE_MARK[low[k]][t - 1]
    return base[:k] + (ch.upper() if base[k].isupper() else ch) + base[k + 1:]
TITLES = {"总", "姐", "哥", "叔", "姨", "阿姨", "师傅", "老师", "经理", "先生", "女士", "小姐", "太太", "工", "董", "主任", "局", "处", "医生", "教练"}

try:
    import jieba
    import jieba.posseg as pseg
    jieba.setLogLevel(60)
except ImportError:          # không có jieba: tách từ theo khớp dài nhất
    jieba = pseg = None


class Pinyiner:
    def __init__(self, hsk_rows, data_dir=None):
        self.single = {}       # từ HSK một âm đọc → [âm tiết]
        self.readings = {}     # từ HSK → [các âm đọc]
        for r in hsk_rows:
            rs = [x.strip() for x in r[1].split(" / ")]
            self.readings[r[0]] = rs
            if len(rs) == 1:
                self.single[r[0]] = syllables(rs[0])
        self.multi = {w for w in self.readings if len(w) >= 2} | {w for w in PHRASES_DICT if len(w) == 2}
        self.vocab = set(PHRASES_DICT) | set(self.readings)
        self.hv, self.cvprop = {}, {}
        try:
            import opencc
            self.s2t = opencc.OpenCC("s2t").convert
        except ImportError:
            self.s2t = lambda x: x
        if jieba:
            jieba.initialize()
            self.multi |= {w for w, n in jieba.dt.FREQ.items() if n >= 20 and 2 <= len(w) <= 3}
        self.seen = {}
        if data_dir:
            import ast, csv
            with open(os.path.join(data_dir, "hanviet.csv"), encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        vals = ast.literal_eval(row["hanviet"])
                    except Exception:
                        vals = [row["hanviet"]]
                    self.hv.setdefault(row["char"], set()).update(v.strip().lower() for v in vals if v.strip())
            ent = {}
            for ln in open(os.path.join(data_dir, "CVDICT.u8"), encoding="utf-8"):
                m = re.match(r"(\S+) (\S+) \[([^\]]+)\] /(.*)/", ln)
                if not m or len(m.group(2)) < 2:
                    continue
                ent.setdefault(m.group(2), []).append((m.group(3), m.group(4).split("/")[0]))
            for w, es in ent.items():
                if all(p[:1].isupper() for p, _ in es):
                    pin, gloss = es[0]
                    gloss = re.split(r"[,;(（]", gloss)[0].strip()
                    gloss = re.sub(r"^(?:[a-zà-ỹđ]+\s+)+", "", gloss).strip()   # bỏ "thành phố", "tỉnh", "vịnh"…
                    self.cvprop[w] = (pin.split(), gloss)

    # ---- tên riêng: xác nhận bằng bản dịch tiếng Việt ----
    def hv_title(self, ch):
        vs = self.hv.get(ch) or self.hv.get(self.s2t(ch)) or ()
        return {x[:1].upper() + x[1:] for x in vs}

    def cap_in(self, vi, ch):
        return any(re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", vi) for t in self.hv_title(ch))

    def pair_in(self, vi, w):
        for i in range(len(w) - 1):
            for x in self.hv_title(w[i]):
                for y in self.hv_title(w[i + 1]):
                    if re.search(r"(?<!\w)" + re.escape(x) + r"[ -]" + re.escape(y) + r"(?!\w)", vi):
                        return True
        return False

    def is_proper(self, w, vi):
        if w in self.readings:
            return self.readings[w][0][:1].isupper()
        return w in self.cvprop and self.pair_in(vi, w)

    def proper_form(self, w, f, syls, vi):
        if not vi or w in self.readings or len(syls) != len(w) or CALENDAR.fullmatch(w):
            return None
        cap = lambda x: x[:1].upper() + x[1:]
        L = len(w)
        if L == 3 and f == "nr" and w[1] in NAME_PREFIX and self.cap_in(vi, w[2]):
            return syls[0] + " " + cap(syls[1]) + " " + cap(syls[2])
        if L >= 3 and w[-1] in "人语话菜族" and (w[:-1] in self.cvprop or w[:-1] in self.readings and
                                                  self.readings[w[:-1]][0][:1].isupper()) and self.cap_in(vi, w[0]):
            return cap(join_word(syls))
        if L >= 2 and w[0] in SURNAMES and w[1:] in TITLES and self.cap_in(vi, w[0]):
            return cap(syls[0]) + " " + join_word(syls[1:])
        if L == 2 and w[0] in NAME_PREFIX and self.cap_in(vi, w[1]):
            return cap(syls[0]) + " " + cap(syls[1])
        if w in self.cvprop:
            pin, gloss = self.cvprop[w]
            if (gloss and gloss[:1].isupper() and gloss in vi) or self.pair_in(vi, w):
                if len(pin) != L:
                    return cap(join_word(syls))
                own = [num2mark(p).lower() for p in pin]
                if any(re.search(r"\d", x) for x in own):
                    own = syls
                groups, cur = [], []
                for k, p in enumerate(pin):
                    if p[:1].isupper() and cur:
                        groups.append(cur); cur = []
                    cur.append(own[k])
                groups.append(cur)
                return " ".join(cap(join_word(g)) for g in groups)
        if f == "nr" and 2 <= L <= 3 and w[0] in SURNAMES and self.pair_in(vi, w[:2]):
            return cap(syls[0]) + " " + cap(join_word(syls[1:]))
        if f in ("ns", "nt", "nz", "nr", "s") and self.pair_in(vi, w):
            for k in range(L - 1, 1, -1):          # 云南旅游 → Yúnnán lǚyóu
                head, rest = w[:k], w[k:]
                if (head in self.vocab or head in self.cvprop) and rest in self.vocab:
                    hs = self.proper_form(head, f, syls[:k], vi) or (
                        cap(join_word(syls[:k])) if self.is_proper(head, vi) else join_word(syls[:k]))
                    return hs + " " + join_word(syls[k:])
            return cap(join_word(syls))
        return None

    # ---- tách từ ----
    def segment(self, text):
        if pseg:
            return [(w, f) for w, f in pseg.lcut(text)]
        segs, i = [], 0
        while i < len(text):
            if not HAN.match(text[i]):
                j = i
                while j < len(text) and not HAN.match(text[j]):
                    j += 1
                segs.append((text[i:j], "x")); i = j; continue
            for L in range(min(8, len(text) - i), 0, -1):
                w = text[i:i + L]
                if L == 1 or (w in self.vocab and all(HAN.match(c) for c in w)):
                    segs.append((w, "")); i += L; break
        return segs

    def char_py(self, text):
        res = pinyin(text, style=Style.TONE, errors=lambda s: list(s))
        out = [x[0] for x in res]
        assert len(out) == len(text), (text, out)
        for k, ch in enumerate(text):
            if ch == "一" and out[k] in ("yì", "yí"):
                out[k] = "yī"
            elif ch == "不" and out[k] == "bú":
                out[k] = "bù"
        return out

    def cover(self, seg):
        """Chia cụm dài thành từ (≥2 chữ) theo khớp dài nhất; chữ lẻ đứng riêng."""
        out, i, hit = [], 0, False
        while i < len(seg):
            for L in range(len(seg) - i, 0, -1):
                if L == 1 or (L < len(seg) and seg[i:i + L] in self.multi):
                    out.append((i, i + L)); hit = hit or L > 1; i += L; break
        return out if hit else None

    def forced_for(self, word, reading, force):
        if force:
            return syllables(force)
        rs = self.readings.get(word)
        if rs and len(rs) == 1:
            return syllables(rs[0])
        if rs and reading:
            key = lambda x: tone_strip(x).replace(" ", "")
            m = [r for r in rs if r.replace(" ", "") == reading.replace(" ", "")] or \
                [r for r in rs if key(r) == key(reading)]
            return syllables(m[0]) if m else syllables(reading)
        return syllables(reading) if reading else None

    def sentence(self, zh, word=None, reading=None, force=None, vi=""):
        segs = self.segment(zh)
        spans, pos = [], 0
        for w, f in segs:
            spans.append((pos, pos + len(w), w, f)); pos += len(w)
        cps = self.char_py(zh)
        forced = self.forced_for(word, reading, force) if word and word in zh else None
        tgt = None
        if forced:
            exact = [a for a, b, w, f in spans if w == word]
            if exact:
                tgt = exact[0]
            else:
                occ = [m.start() for m in re.finditer(re.escape(word), zh)]
                for a in occ:
                    host = next(sp for sp in spans if sp[0] <= a < sp[1])
                    if not (host[2] in self.readings and host[2] != word and len(host[2]) > len(word)):
                        tgt = a; break
                if tgt is None and occ:
                    tgt = occ[0]
            nhan = len([c for c in word if HAN.match(c)])
            if tgt is not None and len(forced) == nhan == len(word):
                for k in range(len(word)):
                    cps[tgt + k] = forced[k]
        tokens = []
        for i, (a, b, w, f) in enumerate(spans):
            if len(w) == 1 and w in SURNAMES and i + 1 < len(spans) and spans[i + 1][2] in TITLES and self.cap_in(vi, w):
                tokens.append(("w", cps[a][:1].upper() + cps[a][1:])); continue
            if not HAN.match(w[0]):
                tokens.append(("w" if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.%+\-]*", w) else "p", w)); continue
            if tgt == a and w == word and forced:
                syls = forced
            elif w in self.single and not (tgt is not None and a <= tgt < b):
                syls = self.single[w]
            else:
                syls = list(cps[a:b])
                if len(w) > 1 and w.endswith("儿") and tone_strip(syls[-1]) == "er":
                    syls = syls[:-2] + [syls[-2] + "r"]
            r = self.fmt(w, f, syls, vi)
            if 2 <= len(w) <= 5 and w not in self.readings and all(HAN.match(c) for c in w):
                self.seen.setdefault(w, {}).setdefault(r, 0)
                self.seen[w][r] += 1
            if (w, f) in PARTICLE and not (tgt is not None and a <= tgt < b):
                tokens.append(("w", PARTICLE[(w, f)])); continue
            if w == "们" and tokens and tokens[-1][0] == "w":
                tokens[-1] = ("w", tokens[-1][1] + "men"); continue
            tokens.append(("w", r))
        return self.render(tokens)

    def fmt(self, w, f, syls, vi=""):
        if len(syls) != len(w):
            return join_word(syls)
        pn = self.proper_form(w, f, syls, vi)
        if pn:
            return pn
        if w not in self.readings and len(w) >= 2:     # cụm do bộ tách từ gộp: 我会, 很大, 太贵 → tách
            if w[0] in SPLIT_HEAD:
                return syls[0] + " " + self.fmt(w[1:], "", syls[1:], vi)
            if len(w) == 2 and w[0] in "这那哪每各本" and w not in DEMONSTR:
                return " ".join(syls)
            if w[0] in NUMERAL and len(w) <= 3 and w[-1] in MEASURE:
                return " ".join(syls)
            if w[0] in MEASURE | set("每") and w[1:] in self.vocab | self.multi:
                return syls[0] + " " + self.fmt(w[1:], "", syls[1:], vi)
        if len(w) == 2 and w[0] in "不没" and w not in self.readings:
            return syls[0] + " " + syls[1]
        if len(w) == 3 and w[0] == w[2] and w[1] in "不没":
            return " ".join([syls[0], "bu" if w[1] == "不" else syls[1], syls[2]])
        if f in ("m", "mq") and w not in self.readings and len(w) > 1 and w[0] in NUMERAL:
            return " ".join(syls)
        if len(w) >= 4:
            parts = self.cover(w)
            if parts:
                return " ".join(self.fmt(w[x:y], "", syls[x:y], vi) if y - x > 1 else syls[x] for x, y in parts)
            if w not in self.readings or len(w) == 4:
                return " ".join(syls)
        return join_word(syls)

    @staticmethod
    def render(tokens):
        out, cap, glue = "", True, True
        for kind, t in tokens:
            if kind == "w":
                if cap:
                    t = t[:1].upper() + t[1:]; cap = False
                out += ("" if glue else " ") + t; glue = False
                continue
            for ch in t:
                if ch in OPEN_Q:
                    cap = cap or out.endswith(":")
                    out += ("" if glue else " ") + '"'; glue = True
                elif ch in CLOSE_Q:
                    out += '"'
                elif ch in "。！？":
                    out += PUNCT[ch]; cap = True
                elif ch == "—":
                    if not out.endswith("—"):
                        out += " —"; glue = False
                elif ch in PUNCT:
                    if ch in "（《":
                        out += ("" if glue else " ") + PUNCT[ch]; glue = True
                    else:
                        out += PUNCT[ch]
                elif ch.isspace():
                    continue
                else:
                    out += ("" if glue else " ") + ch; glue = ch in "-/"
        return out.strip()


def main():
    hsk_p, top_p, vd_dir, out_p = sys.argv[1:5]
    hsk = json.load(open(hsk_p, encoding="utf-8"))
    top = json.load(open(top_p, encoding="utf-8"))
    P = Pinyiner(hsk, sys.argv[5] if len(sys.argv) > 5 else None)
    words = {r[0] for r in hsk}
    ex = {}
    for fn in sorted(glob.glob(f"{vd_dir}/*.tsv")):
        for line in open(fn, encoding="utf-8").read().splitlines():
            f = [x.strip() for x in line.split("\t")]
            if len(f) < 4 or f[0] not in words or f[0] not in f[2]:
                continue
            ex[f[0]] = f
    h = {}
    for w, f in ex.items():
        h[w] = [f[1], f[2], P.sentence(f[2], w, f[4] if len(f) > 4 and f[4] else None, vi=f[3]), f[3]]
    t = {}
    for d in top:
        for r in d["notes"]:
            w, py, exz = r[0], r[1], r[5]
            if not exz:
                continue
            core = re.sub(r"（[^）]*）", "", w)
            wpy = re.sub(r"\s*[（(][^）)]*[）)]", "", py).strip()
            if core in exz and HAN.search(core) and "—" not in core:
                t[d["id"] + "|" + w] = P.sentence(exz, core, force=wpy, vi=r[6])
            else:
                t[d["id"] + "|" + w] = P.sentence(exz, vi=r[6])
    chars = set()
    for r in hsk:
        chars.update(c for c in r[0] if HAN.match(c))
    for v in h.values():
        chars.update(c for c in v[1] if HAN.match(c))
    c = {}
    for ch in sorted(chars):
        c[ch] = P.char_py(ch)[0]
    p = {}
    for r in hsk:
        rs = P.readings[r[0]]
        if len(rs) > 1 and all(HAN.match(x) for x in r[0]):
            got = P.char_py(r[0])
            key = lambda x: tone_strip(x).replace(" ", "")
            m = [x for x in rs if x.replace(" ", "") == "".join(got)] or [x for x in rs if key(x) == key("".join(got))]
            p[r[0]] = m[0] if m else " ".join(got)
    x = {}
    for w, rs in P.seen.items():
        r, n = max(rs.items(), key=lambda kv: kv[1])
        if r[:1].isupper() and n >= 2 or n >= 3 and w not in PHRASES_DICT or n >= 6:
            x[w] = r
    json.dump({"h": h, "t": t, "c": c, "p": p, "x": x}, open(out_p, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"bảng gợi ý: chữ {len(c)} · từ nhiều âm {len(p)} · cụm {len(x)}")
    print(f"câu ví dụ HSK {len(h)}/{len(hsk)} · chuyên đề {len(t)}")


if __name__ == "__main__":
    main()
