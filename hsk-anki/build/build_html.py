#!/usr/bin/env python3
"""Ghép app.html với dữ liệu từ vựng.

Cách dùng: python3 build_html.py <hsk.json> <topics.json> <vd.json> <thư_mục_ra> [--mc mc.json]

Tạo ra:
  index.html, hsk.json, topics.json, vd.json
                                       bản tải dữ liệu bằng fetch (dùng cho artifact / GitHub Pages);
                                       vd.json (câu ví dụ) tải ngầm sau khi app đã mở
  hsk-anki-offline.html                bản một tệp, nhúng sẵn dữ liệu, mở trực tiếp không cần mạng

Với --mc (gói kịch bản MC riêng, không đưa lên kho công khai):
  mc.json                              index.html tự tải nếu có, thêm bộ thẻ MC và nội dung màn Luyện nói
  hsk-mc-offline.html                  bản offline nhúng cả gói MC; bản hsk-anki-offline.html không bao giờ chứa nó
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def main():
    args = sys.argv[1:]
    mc_path = None
    if "--mc" in args:
        i = args.index("--mc")
        mc_path = args[i + 1]
        del args[i:i + 2]
    hsk_path, top_path, vd_path, out = args[:4]
    hsk = json.load(open(hsk_path, encoding="utf-8"))
    top = json.load(open(top_path, encoding="utf-8"))
    vd = json.load(open(vd_path, encoding="utf-8"))
    tpl = open(os.path.join(HERE, "app.html"), encoding="utf-8").read()
    for mark in ("/*__HSK__*/", "/*__TOP__*/", "/*__VD__*/", "/*__MC__*/", "/*__SIZES__*/{h:0, t:0}"):
        assert tpl.count(mark) == 1, mark

    hsk_txt, top_txt, vd_txt = compact(hsk), compact(top), compact(vd)
    sizes = {"h": len(hsk_txt.encode()), "t": len(top_txt.encode())}
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "hsk.json"), "w", encoding="utf-8").write(hsk_txt)
    open(os.path.join(out, "topics.json"), "w", encoding="utf-8").write(top_txt)
    open(os.path.join(out, "vd.json"), "w", encoding="utf-8").write(vd_txt)

    base = tpl.replace("/*__SIZES__*/{h:0, t:0}", compact(sizes))
    full = base
    # Không có --mc: ghi null để trang khỏi đi tìm mc.json. Có --mc: để trống, index.html tải mc.json.
    online = base.replace("/*__MC__*/", "" if mc_path else "null").replace("/*__HSK__*/", "").replace("/*__TOP__*/", "").replace("/*__VD__*/", "")
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(online)

    offline = base.replace("/*__MC__*/", "null").replace("/*__HSK__*/", hsk_txt.replace("<", "\\u003c")).replace(
        "/*__TOP__*/", top_txt.replace("<", "\\u003c")).replace("/*__VD__*/", vd_txt.replace("<", "\\u003c"))
    open(os.path.join(out, "hsk-anki-offline.html"), "w", encoding="utf-8").write(offline)

    if mc_path:
        mc_txt = compact(json.load(open(mc_path, encoding="utf-8")))
        open(os.path.join(out, "mc.json"), "w", encoding="utf-8").write(mc_txt)
        mc_off = full.replace("/*__MC__*/", mc_txt.replace("<", "\\u003c")).replace(
            "/*__HSK__*/", hsk_txt.replace("<", "\\u003c")).replace(
            "/*__TOP__*/", top_txt.replace("<", "\\u003c")).replace("/*__VD__*/", vd_txt.replace("<", "\\u003c"))
        open(os.path.join(out, "hsk-mc-offline.html"), "w", encoding="utf-8").write(mc_off)
        print(f"gói MC: mc.json {len(mc_txt.encode()) // 1024} KB · hsk-mc-offline.html {len(mc_off.encode()) // 1024} KB")

    n_top = sum(len(d["notes"]) for d in top)
    print(f"HSK {len(hsk)} từ · chuyên đề {len(top)} bộ / {n_top} mục · ví dụ {len(vd['h'])} + {len(vd['t'])} · "
          f"index.html {len(online) // 1024} KB · offline {len(offline.encode()) // 1024} KB")


if __name__ == "__main__":
    main()
