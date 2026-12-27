# -*- coding: utf-8 -*-
"""
JAVA共學趣｜PPTX → 心智圖 × 深入淺出 Java 教學頁產生器

- 只使用 Python 標準函式庫（zipfile + xml.etree），可在 Portable 內建 Python 3.10 直接執行
- 解析投影片標題、條列階層（依字級／粗體／縮排推斷）、表格、SmartArt、講者備註與圖片
- 比對 java_teaching_kb 知識庫，產生：簡報架構心智圖、Java 觀念心智圖、逐頁精講、
  觀念深潛（白話比喻／專業解析／流程圖／程式範例逐行解說／陷阱／1Z0-830 考點）、
  實作對照、自我檢測與術語表

單獨使用（命令列）：
    python pptx_tutorial.py 簡報.pptx [--day 11] [--title 標題] [--out 輸出.html]
"""

import datetime
import html
import io
import json
import math
import os
import posixpath
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

import java_teaching_kb as KB

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
DGM = "{http://schemas.openxmlformats.org/drawingml/2006/diagram}"
UNIT = 9144  # EMU per 1/100 inch

MAX_IMAGE_BYTES = 600 * 1024
MAX_IMAGES = 30
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}


# ===========================================================================
# 1. PPTX 解析
# ===========================================================================
def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _rels(z, part):
    folder, fname = posixpath.split(part)
    rel_path = posixpath.join(folder, "_rels", fname + ".rels")
    if rel_path not in z.namelist():
        return {}
    out = {}
    for r in ET.fromstring(z.read(rel_path)):
        if r.get("TargetMode") == "External":
            continue
        tgt = r.get("Target", "")
        full = tgt.lstrip("/") if tgt.startswith("/") else posixpath.normpath(posixpath.join(folder, tgt))
        out[r.get("Id")] = (r.get("Type", "").rsplit("/", 1)[-1], full)
    return out


def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _lst_defaults(body):
    """txBody/lstStyle 中各層級的預設字級與粗體：{lvl: (size, bold)}。"""
    out = {}
    lst = body.find(A + "lstStyle") if body is not None else None
    if lst is None:
        return out
    for i in range(1, 10):
        lp = lst.find(f"{A}lvl{i}pPr")
        d = lp.find(A + "defRPr") if lp is not None else None
        if d is not None:
            out[i - 1] = (int(d.get("sz")) / 100 if d.get("sz") else None,
                          (d.get("b") in ("1", "true")) if d.get("b") is not None else None)
    return out


def _para(p, defaults=None):
    """回傳 (文字, lvl, marL, 字級pt, 粗體)。"""
    parts = []
    size = None
    bold = None
    for node in p:
        tag = _local(node.tag)
        if tag in ("r", "fld"):
            t = node.find(A + "t")
            txt = (t.text or "") if t is not None else ""
            parts.append(txt)
            rpr = node.find(A + "rPr")
            if txt.strip() and rpr is not None:
                if size is None and rpr.get("sz"):
                    size = int(rpr.get("sz")) / 100
                if bold is None and rpr.get("b") is not None:
                    bold = rpr.get("b") in ("1", "true")
        elif tag == "br":
            parts.append(" ")
    text = _norm("".join(parts))
    ppr = p.find(A + "pPr")
    lvl = int(ppr.get("lvl", "0")) if ppr is not None else 0
    marl = int(ppr.get("marL", "0")) if ppr is not None and ppr.get("marL") else 0
    dr = ppr.find(A + "defRPr") if ppr is not None else None
    if dr is not None:
        if size is None and dr.get("sz"):
            size = int(dr.get("sz")) / 100
        if bold is None and dr.get("b") is not None:
            bold = dr.get("b") in ("1", "true")
    if defaults and lvl in defaults:
        dsz, db = defaults[lvl]
        if size is None and dsz:
            size = dsz
        if bold is None and db is not None:
            bold = db
    if size is None:
        epr = p.find(A + "endParaRPr")
        if epr is not None and epr.get("sz"):
            size = int(epr.get("sz")) / 100
    return text, lvl, marl, size, bool(bold)


def _xfrm(el, path):
    x = el.find(path)
    if x is None:
        return None
    off, ext = x.find(A + "off"), x.find(A + "ext")
    if off is None:
        return None
    return (int(off.get("x", 0)), int(off.get("y", 0)),
            int(ext.get("cx", 0)) if ext is not None else 0,
            int(ext.get("cy", 0)) if ext is not None else 0)


class _Slide:
    def __init__(self, index):
        self.index = index
        self.items = []      # 文字段落
        self.tables = []     # [[cell, ...], ...]
        self.images = []     # {"media","x","y","w","h","alt"}
        self.notes = ""


def _walk(tree, slide, z, rels, mapper, order):
    for ch in tree:
        tag = _local(ch.tag)
        if tag == "grpSp":
            g = ch.find(P + "grpSpPr/" + A + "xfrm")
            sub = mapper
            if g is not None:
                off, ext = g.find(A + "off"), g.find(A + "ext")
                coff, cext = g.find(A + "chOff"), g.find(A + "chExt")
                if None not in (off, ext, coff, cext):
                    ox, oy = int(off.get("x")), int(off.get("y"))
                    cx, cy = int(coff.get("x")), int(coff.get("y"))
                    sx = int(ext.get("cx")) / max(1, int(cext.get("cx")))
                    sy = int(ext.get("cy")) / max(1, int(cext.get("cy")))

                    def sub(x, y, _m=mapper, ox=ox, oy=oy, cx=cx, cy=cy, sx=sx, sy=sy):
                        return _m(ox + (x - cx) * sx, oy + (y - cy) * sy)
            _walk(ch, slide, z, rels, sub, order)
        elif tag == "sp":
            nv = ch.find(P + "nvSpPr")
            cnv = nv.find(P + "cNvPr") if nv is not None else None
            name = cnv.get("name", "") if cnv is not None else ""
            ph_el = nv.find(P + "nvPr/" + P + "ph") if nv is not None else None
            ph = (ph_el.get("type", "body") if ph_el is not None else None)
            box = _xfrm(ch, P + "spPr/" + A + "xfrm")
            if box:
                x, y = mapper(box[0], box[1])
                w = box[2]
            else:
                x, y, w = 0, (0 if ph in ("title", "ctrTitle") else 1_000_000), 0
            body = ch.find(P + "txBody")
            if body is None:
                continue
            defaults = _lst_defaults(body)
            for pi, p in enumerate(body.findall(A + "p")):
                text, lvl, marl, size, bold = _para(p, defaults)
                if not text:
                    continue
                if size is None:
                    if ph in ("title", "ctrTitle"):
                        size = 36
                    elif ph == "subTitle":
                        size = 20
                    elif ph is not None:
                        size = max(14, 24 - lvl * 2)
                    else:
                        size = 18
                indent = (marl if marl else lvl * 40 * UNIT)
                order[0] += 1
                slide.items.append({
                    "text": text, "lvl": lvl, "size": size, "bold": bold or ph in ("title", "ctrTitle"),
                    "x": x / UNIT, "ix": (x + indent) / UNIT, "y": y / UNIT, "w": w / UNIT,
                    "ph": ph, "name": name, "pi": pi, "order": order[0],
                })
        elif tag == "graphicFrame":
            box = _xfrm(ch, P + "xfrm")
            x, y = mapper(box[0], box[1]) if box else (0, 0)
            tbl = ch.find(".//" + A + "tbl")
            if tbl is not None:
                rows = []
                for tr in tbl.findall(A + "tr"):
                    cells = []
                    for tc in tr.findall(A + "tc"):
                        cells.append(_norm(" ".join(_para(p)[0] for p in tc.iter(A + "p"))))
                    if any(cells):
                        rows.append(cells)
                if rows:
                    slide.tables.append(rows)
                continue
            rel_ids = ch.find(".//" + DGM + "relIds")
            if rel_ids is not None:  # SmartArt
                dm = rels.get(rel_ids.get(R + "dm"))
                if dm and dm[1] in z.namelist():
                    data = ET.fromstring(z.read(dm[1]))
                    for pt in data.iter(DGM + "pt"):
                        if pt.get("type") not in (None, "node"):
                            continue
                        for p in pt.iter(A + "p"):
                            text = _para(p)[0]
                            if text:
                                order[0] += 1
                                slide.items.append({
                                    "text": text, "lvl": 1, "size": 16, "bold": False,
                                    "x": x / UNIT, "ix": x / UNIT + 40, "y": y / UNIT, "w": 0,
                                    "ph": None, "name": "SmartArt", "pi": order[0], "order": order[0],
                                })
        elif tag == "pic":
            blip = ch.find(".//" + A + "blip")
            if blip is None:
                continue
            rel = rels.get(blip.get(R + "embed"))
            if not rel:
                continue
            box = _xfrm(ch, P + "spPr/" + A + "xfrm")
            cnv = ch.find(P + "nvPicPr/" + P + "cNvPr")
            alt = (cnv.get("descr") or cnv.get("title") or "") if cnv is not None else ""
            x, y = mapper(box[0], box[1]) if box else (0, 0)
            slide.images.append({
                "media": rel[1], "x": x / UNIT, "y": y / UNIT,
                "w": (box[2] / UNIT) if box else 0, "h": (box[3] / UNIT) if box else 0, "alt": _norm(alt),
            })


def _notes_text(z, part):
    try:
        root = ET.fromstring(z.read(part))
    except Exception:
        return ""
    lines = []
    for sp in root.iter(P + "sp"):
        ph = sp.find(P + "nvSpPr/" + P + "nvPr/" + P + "ph")
        if ph is None or ph.get("type") not in ("body", None):
            continue
        if ph.get("type") is None and ph.get("idx") is None:
            continue
        body = sp.find(P + "txBody")
        if body is None:
            continue
        for p in body.findall(A + "p"):
            t = _para(p)[0]
            if t and not re.fullmatch(r"\d{1,3}", t):
                lines.append(t)
    return "\n".join(lines)


def _build_tree(items):
    """依字級、粗體、縮排（相對於所在欄位）推斷條列階層。"""
    root = {"text": "", "children": []}
    stack = []
    tol = 3.05  # 同字級、同縮排、只差粗體 → 視為同層
    for it in items:
        weight = it["size"] + (3 if it["bold"] else 0) - min(max(it["rel"], 0) / 6.0, 12)
        node = {"text": it["text"], "children": []}
        while stack and stack[-1][0] <= weight + tol:
            stack.pop()
        (stack[-1][1] if stack else root)["children"].append(node)
        stack.append((weight, node))
    return root["children"]


def parse_pptx(data: bytes) -> dict:
    z = zipfile.ZipFile(io.BytesIO(data))
    names = set(z.namelist())
    pres = ET.fromstring(z.read("ppt/presentation.xml"))
    sz = pres.find(P + "sldSz")
    slide_w = int(sz.get("cx")) / UNIT if sz is not None else 1333
    slide_h = int(sz.get("cy")) / UNIT if sz is not None else 750
    prels = _rels(z, "ppt/presentation.xml")
    parts = []
    lst = pres.find(P + "sldIdLst")
    for sid in (lst if lst is not None else []):
        rel = prels.get(sid.get(R + "id"))
        if rel and rel[1] in names:
            parts.append(rel[1])

    core_title = ""
    if "docProps/core.xml" in names:
        try:
            core = ET.fromstring(z.read("docProps/core.xml"))
            t = core.find("{http://purl.org/dc/elements/1.1/}title")
            core_title = _norm(t.text if t is not None else "")
        except Exception:
            pass

    slides = []
    for i, part in enumerate(parts, start=1):
        s = _Slide(i)
        rels = _rels(z, part)
        root = ET.fromstring(z.read(part))
        tree = root.find(P + "cSld/" + P + "spTree")
        if tree is not None:
            _walk(tree, s, z, rels, lambda x, y: (x, y), [0])
        for typ, target in rels.values():
            if typ == "notesSlide" and target in names:
                s.notes = _notes_text(z, target)
        slides.append(s)

    # ---- 頁尾、頁碼偵測（重複出現在多張投影片的上／下緣小字）
    n = len(slides)
    counts = {}
    for s in slides:
        for t in {it["text"].lower() for it in s.items}:
            counts[t] = counts.get(t, 0) + 1
    need = max(2, math.ceil(n * 0.6))
    footer_texts = set()
    if n >= 2:
        for s in slides:
            for it in s.items:
                key = it["text"].lower()
                edge = it["y"] >= slide_h * 0.86 or it["y"] <= slide_h * 0.06 or it["size"] <= 12
                if counts.get(key, 0) >= need and edge and len(key) <= 60:
                    footer_texts.add(key)
    page_re = re.compile(r"^\d{1,3}\s*(/|／|of)\s*\d{1,3}$", re.I)
    bare_num = re.compile(r"^\d{1,3}$")
    course_label = ""
    for s in slides:
        kept = []
        for it in s.items:
            key = it["text"].lower()
            if it["ph"] in ("ftr", "sldNum", "dt"):
                continue
            if key in footer_texts:
                course_label = course_label or it["text"]
                continue
            edge = it["y"] >= slide_h * 0.86 or it["y"] <= slide_h * 0.06
            if page_re.match(it["text"]) or (bare_num.match(it["text"]) and (edge or it["size"] <= 14)):
                continue
            kept.append(it)
        s.items = kept

    out_slides = []
    for s in slides:
        items = s.items
        # ---- 標題
        title_items = [it for it in items if it["ph"] in ("title", "ctrTitle")]
        if not title_items:
            named = [it for it in items if "title" in it["name"].lower() and "sub" not in it["name"].lower()]
            if named:
                title_items = [max(named, key=lambda it: it["size"])]
        if not title_items:
            top = [it for it in items if it["y"] <= slide_h * 0.35 and it["size"] >= 24]
            if top:
                title_items = [max(top, key=lambda it: (it["size"], -it["y"]))]
        title = _norm(" ".join(it["text"] for it in title_items))
        title_size = max([it["size"] for it in title_items], default=32)
        title_y = min([it["y"] for it in title_items], default=0)
        rest = [it for it in items if it not in title_items]
        # ---- 標題上方的小標（kicker）
        kicker = ""
        kicks = [it for it in rest if it["y"] <= max(title_y, slide_h * 0.12) + 1 and it["size"] <= 16 and it["y"] <= slide_h * 0.2]
        if kicks and title:
            kicker = kicks[0]["text"]
            rest = [it for it in rest if it is not kicks[0]]
        # ---- 圖片上的重複小標籤（例如圖示上的 Model / View / Controller）
        deduped = []
        seen = []
        for it in sorted(rest, key=lambda it: it["order"]):
            low = it["text"].lower()
            if it["size"] <= 14 and len(low) <= 20 and any(low in prev and low != prev for prev in seen):
                continue
            seen.append(low)
            deduped.append(it)
        # ---- 閱讀順序：左欄 → 右欄，由上而下
        def col(it):
            return 1 if it["x"] >= slide_w * 0.45 else 0
        deduped.sort(key=lambda it: (col(it), round(it["y"]), it["x"], it["pi"]))
        colmin = {}
        for it in deduped:
            colmin[col(it)] = min(colmin.get(col(it), it["ix"]), it["ix"])
        for it in deduped:
            it["rel"] = it["ix"] - colmin[col(it)]
        tree = _build_tree(deduped)
        out_slides.append({
            "index": s.index,
            "title": title,
            "titleSize": title_size,
            "kicker": kicker,
            "tree": tree,
            "texts": [it["text"] for it in deduped],
            "tables": s.tables,
            "images": s.images,
            "notes": s.notes,
        })

    # ---- 封面、課程資訊
    deck_title = ""
    subtitle = ""
    instructor = ""
    cover = out_slides[0] if out_slides else None
    if cover:
        joined = " ".join([cover["title"]] + cover["texts"])
        m = re.search(r"(講師|授課|Instructor|Speaker)\s*[:：]\s*([^\s／/|]+)", joined, re.I)
        if m:
            instructor = m.group(2)
        is_cover = len(cover["texts"]) <= 5 and not cover["tables"] and (len(out_slides) > 1)
        cover["isCover"] = is_cover
        if is_cover:
            deck_title = cover["title"]
            for t in cover["texts"]:
                if re.search(r"講師|授課|Instructor|Speaker", t, re.I):
                    continue
                if len(t) <= 24:
                    subtitle = t
                    break
    for s in out_slides:
        s.setdefault("isCover", False)
    if re.match(r"^(PowerPoint|Presentation|簡報|投影片|Slide)\s*(簡報|Presentation)?\s*\d*$", core_title, re.I):
        core_title = ""
    if not deck_title:
        deck_title = core_title or (out_slides[0]["title"] if out_slides else "Java 簡報")
    full_title = deck_title + (" " + subtitle if subtitle and subtitle.lower() not in deck_title.lower() else "")

    media = {}
    for s in out_slides:
        for img in s["images"]:
            path = img["media"]
            ext = os.path.splitext(path)[1].lower()
            info = z.getinfo(path) if path in names else None
            if info and ext in IMAGE_EXTS and info.file_size <= MAX_IMAGE_BYTES and len(media) < MAX_IMAGES:
                media[path] = z.read(path)
    return {
        "slideW": slide_w, "slideH": slide_h,
        "deckTitle": full_title.strip(), "instructor": instructor, "courseLabel": course_label,
        "slides": out_slides, "media": media,
    }


# ===========================================================================
# 2. 知識庫比對
# ===========================================================================
_COMPILED = None


def _compiled():
    global _COMPILED
    if _COMPILED is None:
        _COMPILED = [(t, [re.compile(p) for p in t["keywords"]]) for t in KB.TOPICS]
    return _COMPILED


def score_text(text, weight=1.0, scores=None):
    scores = {} if scores is None else scores
    for t, pats in _compiled():
        hits = sum(1 for rx in pats if rx.search(text))
        if hits:
            scores[t["id"]] = scores.get(t["id"], 0) + weight * (1 + 0.5 * (hits - 1))
    return scores


def _walk_tree(nodes, depth=0):
    for nd in nodes:
        yield nd, depth
        yield from _walk_tree(nd["children"], depth + 1)


def match_topics(deck, companion_files=None, max_related=2):
    tmap = KB.topic_map()
    deck_scores = {}
    title_hits = set()
    for s in deck["slides"]:
        sc = {}
        if s.get("isCover"):
            s["topicScores"] = sc
            continue
        if s["title"]:
            score_text(s["title"], 3, sc)
            title_hits.update(score_text(s["title"]).keys())
        for nd, depth in _walk_tree(s["tree"]):
            heading = bool(nd["children"])
            score_text(nd["text"], 2 if heading else 1, sc)
            if heading:
                title_hits.update(score_text(nd["text"]).keys())
        for row in (r for tbl in s["tables"] for r in tbl):
            score_text(" ".join(row), 1, sc)
        if s["notes"]:
            score_text(s["notes"], 0.5, sc)
        s["topicScores"] = sc
        for k, v in sc.items():
            deck_scores[k] = deck_scores.get(k, 0) + v
    for f in companion_files or []:
        f["topicScores"] = score_text(f["code"], 1)

    matched = [tid for tid in deck_scores]
    core = {tid for tid in matched if deck_scores[tid] >= 2 or tid in title_hits}
    related = []
    for tid in sorted(core, key=lambda t: -deck_scores[t]):
        for r in tmap[tid].get("related", []):
            if r not in matched and r not in related and len(related) < max_related:
                related.append(r)
    # 依課程順序（由淺入深）排列；核心／延伸以標籤區分
    ordered = sorted(matched + related, key=lambda t: tmap[t]["order"])
    level = {t: ("core" if t in core else "ext") for t in ordered}
    appear = {t: [s["index"] for s in deck["slides"] if t in s["topicScores"]] for t in ordered}
    return ordered, level, appear, deck_scores


# ===========================================================================
# 3. HTML 產生
# ===========================================================================
esc = html.escape

JAVA_KW = set("""abstract assert boolean break byte case catch char class const continue default do double else enum
extends final finally float for goto if implements import instanceof int interface long native new package private
protected public return short static strictfp super switch synchronized this throw throws transient try void volatile
while var record yield sealed permits when true false null""".split())
_TOK = re.compile(
    r'(?P<cm>//.*$|/\*.*?\*/)|(?P<st>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|(?P<an>@\w+)'
    r'|(?P<nu>\b\d[\d_]*(?:\.\d+)?[LlFfDd]?\b)|(?P<id>[A-Za-z_$][A-Za-z0-9_$]*)|(?P<ot>.)', re.S)


def highlight_java(line):
    s = line.strip()
    if s.startswith("/*") or s.startswith("*"):
        return f'<span class="t-c">{esc(line)}</span>'
    out = []
    for m in _TOK.finditer(line):
        k, v = m.lastgroup, esc(m.group())
        if k == "cm":
            out.append(f'<span class="t-c">{v}</span>')
        elif k == "st":
            out.append(f'<span class="t-s">{v}</span>')
        elif k == "an":
            out.append(f'<span class="t-a">{v}</span>')
        elif k == "nu":
            out.append(f'<span class="t-n">{v}</span>')
        elif k == "id":
            if m.group() in JAVA_KW:
                out.append(f'<span class="t-k">{v}</span>')
            elif m.group()[0].isupper():
                out.append(f'<span class="t-t">{v}</span>')
            else:
                out.append(v)
        else:
            out.append(v)
    return "".join(out)


def md(text):
    """極簡行內 Markdown：`code`、**粗體**、網址。"""
    s = esc(text or "")
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(https?://[^\s<）)]+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', s)
    return s


def split_annotated(code):
    lines, notes = [], {}
    for i, raw in enumerate(code.split("\n"), start=1):
        m = re.search(r"\s*//#\s?(.*)$", raw)
        if m:
            notes[i] = m.group(1).strip()
            raw = raw[:m.start()].rstrip()
        lines.append(raw)
    return lines, notes


def render_code(lines, notes, file_title, cid, generic=None):
    rows = []
    shown_tags = set()
    for i, ln in enumerate(lines, start=1):
        rows.append(f'<tr><td class="ln">{i}</td><td class="src"><code>{highlight_java(ln) or "&#8203;"}</code></td></tr>')
        if i in notes:
            rows.append(f'<tr class="note-row"><td></td><td><div class="ln-note"><span class="ln-tag">L{i}</span>{md(notes[i])}</div></td></tr>')
        elif generic and i in generic:
            g = generic[i]
            tag = g.get("tag", "")
            if tag in ("敘述與運算", "多行註解"):
                continue  # 只是重述程式碼本身，略過以免干擾閱讀
            detail = "" if tag in shown_tags else f' — {md(g.get("detail", ""))}'
            shown_tags.add(tag)
            rows.append(
                f'<tr class="note-row"><td></td><td><div class="ln-note"><span class="ln-tag">{esc(tag)}</span>'
                f'<strong>{md(g.get("summary", ""))}</strong>{detail}</div></td></tr>')
    raw = "\n".join(lines)
    return (
        f'<figure class="code" id="{cid}"><figcaption><span class="file">{esc(file_title)}</span>'
        f'<span class="sp"></span><button type="button" class="chip-btn toggle-notes" aria-pressed="true">逐行解說</button>'
        f'<button type="button" class="chip-btn copy-code">複製</button></figcaption>'
        f'<div class="code-body"><table><tbody>{"".join(rows)}</tbody></table></div>'
        f'<pre class="raw" hidden>{esc(raw)}</pre></figure>'
    )


def _tree_html(nodes):
    if not nodes:
        return ""
    lis = []
    for nd in nodes:
        lis.append(f"<li><span>{md(nd['text'])}</span>{_tree_html(nd['children'])}</li>")
    return f"<ul>{''.join(lis)}</ul>"


def _count_nodes(nodes):
    return sum(1 + _count_nodes(n["children"]) for n in nodes)


def _cut(s, n=90):
    return s if len(s) <= n else s[: n - 1] + "…"


def suggest_title(deck, day=None):
    content = [s["title"] for s in deck["slides"] if not s.get("isCover") and s["title"]]
    uniq = []
    for t in content:
        if t not in uniq:
            uniq.append(t)
    topic = "、".join(uniq[:3]) if uniq else deck["deckTitle"]
    if len(uniq) > 3:
        topic += " 等"
    prefix = f"Day {day}｜" if day else ""
    return f"{prefix}{topic}｜心智圖 × 深入淺出教學"


def _mind_deck(deck, day):
    nid = [0]

    def mk(text, **kw):
        nid[0] += 1
        d = {"id": f"d{nid[0]}", "text": _cut(text), "children": []}
        d.update(kw)
        return d

    def conv(nodes):
        out = []
        for nd in nodes:
            m = mk(nd["text"])
            m["children"] = conv(nd["children"])
            out.append(m)
        return out

    sub = " · ".join(x for x in [f"Day {day}" if day else "", f"講師：{deck['instructor']}" if deck["instructor"] else ""] if x)
    root = mk(deck["deckTitle"], sub=sub)
    for s in deck["slides"]:
        if s.get("isCover"):
            continue
        br = mk(f"{s['index']:02d}  {s['title'] or '第 %d 頁' % s['index']}", target=f"#slide-{s['index']}")
        br["children"] = conv(s["tree"])
        for tbl in s["tables"]:
            head = " / ".join(c for c in tbl[0] if c)
            br["children"].append(mk(f"表格：{_cut(head, 40)}（{len(tbl)} 列）"))
        root["children"].append(br)
    return root


def _mind_concepts(order, level):
    tmap = KB.topic_map()
    nid = [0]

    def mk(text, **kw):
        nid[0] += 1
        d = {"id": f"c{nid[0]}", "text": text, "children": []}
        d.update(kw)
        return d

    core = sum(1 for t in order if level[t] == "core")
    root = mk("Java 觀念地圖", sub=f"{core} 個核心觀念 · {len(order) - core} 個延伸")
    for cat in KB.CATEGORIES:
        tids = [t for t in order if tmap[t]["category"] == cat["id"]]
        if not tids:
            continue
        c = mk(f"{cat['icon']} {cat['label']}")
        for tid in tids:
            t = tmap[tid]
            tn = mk(t["title"], target=f"#topic-{tid}", kind=level[tid])
            tn["children"] = [mk(p) for p in t.get("mind", [])]
            c["children"].append(tn)
        root["children"].append(c)
    return root


def build_page(deck, *, title, source_filename, source_url="", day=None, companion_files=None,
               analyze_line=None, media_base="", generated_at=None, slug="tutorial"):
    """回傳 (html_text, meta, media_files)；media_files 為 [(相對檔名, bytes)]。"""
    tmap = KB.topic_map()
    companion_files = [dict(f) for f in (companion_files or [])]
    order, level, appear, deck_scores = match_topics(deck, companion_files)
    generated_at = generated_at or datetime.datetime.now()
    content_slides = [s for s in deck["slides"] if not s.get("isCover")]
    bullet_count = sum(_count_nodes(s["tree"]) for s in content_slides)
    quiz_items = [(tid, q) for tid in order for q in tmap[tid]["quiz"]]
    core_ids = [t for t in order if level[t] == "core"]

    # ---- 圖片輸出
    media_files = []
    media_url = {}
    for i, (path, data) in enumerate(deck["media"].items(), start=1):
        fname = f"img{i:02d}{os.path.splitext(path)[1].lower()}"
        media_files.append((fname, data))
        media_url[path] = f"{media_base.rstrip('/')}/{fname}" if media_base else fname

    def topic_chips(tids, small=False):
        return "".join(
            f'<a class="chip {"core" if level.get(t) == "core" else "ext"}{" sm" if small else ""}" href="#topic-{t}">{esc(tmap[t]["title"])}</a>'
            for t in tids if t in tmap)

    # ---- 30 秒速記 + 學習路徑
    recap = "".join(
        f'<a class="recap" href="#topic-{t}"><span class="recap-cat">{esc(next(c["icon"] for c in KB.CATEGORIES if c["id"] == tmap[t]["category"]))}</span>'
        f'<strong>{esc(tmap[t]["title"])}</strong><span>{md(tmap[t]["oneLiner"])}</span></a>'
        for t in (core_ids or order)[:12])
    roadmap = "".join(
        f'<li><label><input type="checkbox" data-topic="{t}"><span class="rm-title">{esc(tmap[t]["title"])}</span></label>'
        f'<span class="badge {level[t]}">{"核心" if level[t] == "core" else "延伸"}</span>'
        f'<a class="rm-go" href="#topic-{t}">前往 →</a></li>'
        for t in order)

    # ---- 逐頁精講
    slide_cards = []
    for s in content_slides:
        sc = s.get("topicScores", {})
        tids = sorted(sc, key=lambda t: (-sc[t], tmap[t]["order"]))
        guide = "".join(
            f'<li><a href="#topic-{t}">{esc(tmap[t]["title"])}</a>：{md(tmap[t]["oneLiner"])}</li>' for t in tids[:4])
        tables = ""
        for tbl in s["tables"]:
            head = "".join(f"<th>{esc(c)}</th>" for c in tbl[0])
            body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in tbl[1:])
            tables += f'<div class="tbl-wrap"><table class="data-tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
        imgs = "".join(
            f'<img loading="lazy" src="{esc(media_url[im["media"]])}" alt="{esc(im["alt"] or (s["title"] + " 投影片圖片"))}">'
            for im in s["images"] if im["media"] in media_url)
        notes = f'<details class="notes"><summary>講者備註</summary><p>{md(s["notes"]).replace(chr(10), "<br>")}</p></details>' if s["notes"] else ""
        learn = "、".join(tmap[t]["title"] for t in tids[:3])
        slide_cards.append(f"""
<article class="slide-card" id="slide-{s['index']}">
  <header class="slide-head">
    <span class="eyebrow">SLIDE {s['index']:02d} / {len(deck['slides']):02d}{(' · ' + esc(s['kicker'])) if s['kicker'] else ''}</span>
    <h3>{esc(s['title'] or '第 %d 頁' % s['index'])}</h3>
    <div class="chips">{topic_chips(tids[:6], small=True)}</div>
  </header>
  <div class="slide-grid">
    <div class="slide-outline">
      <h4>📋 投影片重點（原文架構）</h4>
      <div class="outline">{_tree_html(s['tree']) or '<p class="muted">（本頁以圖片為主）</p>'}</div>
      {tables}{notes}
    </div>
    <aside class="slide-guide">
      {('<div class="slide-imgs">' + imgs + '</div>') if imgs else ''}
      <h4>🧭 白話導讀</h4>
      {('<p class="learn">本頁你會學到：<strong>' + esc(learn) + '</strong></p>') if learn else ''}
      <ul class="guide">{guide or '<li class="muted">本頁沒有對應到知識庫主題，請參考原文重點。</li>'}</ul>
    </aside>
  </div>
</article>""")

    # ---- 觀念深潛
    topic_cards = []
    annotated_total = 0
    for idx, tid in enumerate(order, start=1):
        t = tmap[tid]
        cat = next(c for c in KB.CATEGORIES if c["id"] == t["category"])
        lines, notes = split_annotated(t["code"])
        annotated_total += len(notes)
        flow = ""
        if t.get("flow"):
            flow = '<div class="block"><h4>🧭 運作流程</h4><ol class="flow">' + "".join(
                f'<li><span class="fn">{i}</span><span>{md(st)}</span></li>' for i, st in enumerate(t["flow"], start=1)) + "</ol></div>"
        uml = ""
        if t.get("uml"):
            u = t["uml"]
            ops = u.get("ctors", []) + u.get("methods", [])
            uml = (f'<div class="block"><h4>📐 UML 類別圖</h4><div class="uml"><div class="uml-name">{esc(u["name"])}</div>'
                   f'<div class="uml-sec">{"".join(f"<div>{esc(x)}</div>" for x in u.get("fields", []))}</div>'
                   f'<div class="uml-sec">{"".join(f"<div>{esc(x)}</div>" for x in ops)}</div></div></div>')
        where = "、".join(f'<a href="#slide-{n}">第 {n} 頁</a>' for n in appear.get(tid, []))
        where_html = f'<span class="where">出現在：{where}</span>' if where else '<span class="where">延伸補充（簡報未直接提到，建議一起學）</span>'
        topic_cards.append(f"""
<article class="topic" id="topic-{tid}">
  <header class="topic-head">
    <div class="topic-meta"><span class="cat">{cat['icon']} {esc(cat['label'])}</span>
      <span class="badge {level[tid]}">{'核心觀念' if level[tid] == 'core' else '延伸觀念'}</span>{where_html}</div>
    <h3><span class="tnum">{idx:02d}</span>{esc(t['title'])}</h3>
    <p class="en">{esc(t['en'])}</p>
    <p class="lead">{md(t['oneLiner'])}</p>
  </header>
  <div class="topic-body">
    <div class="block plain"><h4>🧸 白話比喻（淺出）</h4><p>{md(t['plain'])}</p></div>
    <div class="block"><h4>🔬 專業解析（深入）</h4><ul class="pro">{''.join(f'<li>{md(x)}</li>' for x in t['pro'])}</ul></div>
    {flow}{uml}
    <div class="block"><h4>💻 程式範例與逐行解說</h4>{render_code(lines, notes, t.get('codeTitle', 'Example.java'), f'code-{tid}')}</div>
    <div class="two">
      <div class="block warn"><h4>⚠️ 常見陷阱</h4><ul>{''.join(f'<li>{md(x)}</li>' for x in t['pitfalls'])}</ul></div>
      <div class="block exam"><h4>🎯 1Z0-830 考點</h4><ul>{''.join(f'<li>{md(x)}</li>' for x in t['exam'])}</ul></div>
    </div>
  </div>
</article>""")

    # ---- 實作對照
    practice_html = ""
    generic_lines = 0
    if companion_files:
        cards = []
        for i, f in enumerate(companion_files):
            lines = f["code"].replace("\r\n", "\n").replace("\ufeff", "").split("\n")
            while lines and not lines[-1].strip():
                lines.pop()
            generic = {}
            if analyze_line:
                for ln_no, ln in enumerate(lines, start=1):
                    try:
                        r = analyze_line(ln, ln_no)
                    except Exception:
                        r = None
                    if r:
                        generic[ln_no] = r
            generic_lines += len(generic)
            sc = f.get("topicScores", {})
            tids = [t for t in sorted(sc, key=lambda t: -sc[t]) if t in level][:6]
            cards.append(
                f'<details class="practice"{" open" if i == 0 else ""}><summary><span class="file">{esc(f["fileName"])}</span>'
                f'<span class="muted">{len(lines)} 行</span><span class="chips">{topic_chips(tids, small=True)}</span></summary>'
                f'{render_code(lines, {}, f["fileName"], "practice-%d" % i, generic)}</details>')
        practice_html = f"""
<section id="practice" class="section">
  <div class="section-head"><span class="eyebrow">PRACTICE</span><h2>🧪 實作對照：同單元範例程式</h2>
  <p>把投影片觀念對照到課堂實作程式，每行都有自動產生的白話解說；點右上角「複製」即可貼到 Eclipse 執行。</p></div>
  {''.join(cards)}
</section>"""

    # ---- 自我檢測
    letters = "ABCDEFGH"
    quiz_cards = []
    for qi, (tid, q) in enumerate(quiz_items, start=1):
        opts = "".join(
            f'<button type="button" class="opt" data-i="{oi}"><span class="opt-key">{letters[oi]}</span><span>{md(o)}</span></button>'
            for oi, o in enumerate(q["options"]))
        quiz_cards.append(
            f'<div class="quiz-card" data-q="{qi}" data-answer="{q["answer"]}">'
            f'<div class="quiz-meta">Q{qi:02d} · <a href="#topic-{tid}">{esc(tmap[tid]["title"])}</a></div>'
            f'<p class="quiz-q">{md(q["q"])}</p><div class="quiz-opts">{opts}</div>'
            f'<div class="quiz-explain" hidden><strong class="verdict"></strong> 正解 {letters[q["answer"]]}｜{md(q["explain"])}</div></div>')

    # ---- 術語表
    terms = []
    seen_terms = set()
    for tid in order:
        for en, zh, desc in tmap[tid].get("terms", []):
            if en.lower() in seen_terms:
                continue
            seen_terms.add(en.lower())
            terms.append(f'<tr><td><strong>{esc(en)}</strong></td><td>{esc(zh)}</td><td>{md(desc)}</td><td><a href="#topic-{tid}">{esc(tmap[tid]["title"])}</a></td></tr>')

    data = {
        "slug": slug,
        "maps": {"deck": _mind_deck(deck, day), "concept": _mind_concepts(order, level)},
        "quizTotal": len(quiz_items),
        "topics": order,
    }
    data_json = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")

    stats = [
        (len(content_slides), "張內容投影片"),
        (bullet_count, "個重點條目"),
        (len(order), "個 Java 觀念"),
        (len(order) + len(companion_files), "支程式範例"),
        (len(quiz_items), "題自我檢測"),
    ]
    stat_html = "".join(f'<div class="stat"><span class="num">{n}</span><span class="lbl">{esc(l)}</span></div>' for n, l in stats)
    meta_line = " · ".join(x for x in [
        f"來源簡報：{esc(source_filename)}",
        f"講師：{esc(deck['instructor'])}" if deck["instructor"] else "",
        esc(deck["courseLabel"]) if deck["courseLabel"] else "",
        f"產生時間：{generated_at.strftime('%Y/%m/%d %H:%M')}",
    ] if x)
    dl = f'<a class="hero-btn ghost" href="{esc(source_url)}" download>⬇ 下載原始簡報</a>' if source_url else ""
    nav = [("overview", "總覽"), ("mindmap", "心智圖"), ("slides", "逐頁精講"), ("concepts", "觀念深潛")]
    if practice_html:
        nav.append(("practice", "實作對照"))
    nav += [("quiz", "自我檢測"), ("glossary", "術語表")]
    nav_html = "".join(f'<a href="#{k}" data-nav="{k}">{v}</a>' for k, v in nav)

    page = TEMPLATE
    repl = {
        "%%TITLE%%": esc(title),
        "%%DECK%%": esc(deck["deckTitle"]),
        "%%DAY%%": f"DAY {day} · " if day else "",
        "%%META%%": meta_line,
        "%%STATS%%": stat_html,
        "%%DL%%": dl,
        "%%NAV%%": nav_html,
        "%%RECAP%%": recap,
        "%%ROADMAP%%": roadmap,
        "%%SLIDES%%": "".join(slide_cards) or '<p class="muted">此簡報沒有內容投影片。</p>',
        "%%TOPICS%%": "".join(topic_cards) or '<p class="muted">沒有比對到知識庫主題。可以在 java_teaching_kb.py 中新增關鍵字。</p>',
        "%%PRACTICE%%": practice_html,
        "%%QUIZ%%": "".join(quiz_cards),
        "%%QTOTAL%%": str(len(quiz_items)),
        "%%TERMS%%": "".join(terms),
        "%%DATA%%": data_json,
        "%%CSS%%": CSS,
        "%%JS%%": JS,
        "%%YEAR%%": str(generated_at.year),
    }
    for k, v in repl.items():
        page = page.replace(k, v)

    meta = {
        "numSlides": len(deck["slides"]),
        "contentSlides": len(content_slides),
        "bulletCount": bullet_count,
        "topicIds": order,
        "coreTopicIds": core_ids,
        "concepts": [tmap[t]["title"] for t in order],
        "quizCount": len(quiz_items),
        "codeExampleCount": len(order) + len(companion_files),
        "annotatedLines": annotated_total + generic_lines,
        "mindmapNodes": _count_nodes([data["maps"]["deck"]]) + _count_nodes([data["maps"]["concept"]]),
        "imageCount": len(media_files),
        "deckTitle": deck["deckTitle"],
        "instructor": deck["instructor"],
        "slideTitles": [s["title"] for s in content_slides],
    }
    return page, meta, media_files


# ===========================================================================
# 4. 頁面樣板（CSS / JS 內嵌，離線可用、無外部相依）
# ===========================================================================
TEMPLATE = """<!doctype html>
<html lang="zh-Hant" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="generator" content="JAVA共學趣 Portable 自動化中心 · PPTX 心智圖教學產生器">
<title>%%TITLE%%｜JAVA共學趣</title>
<script>(function(){try{var q=(location.search.match(/[?&]theme=(light|dark)/)||[])[1];var t=q||localStorage.getItem('javaings-theme');if(!t){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}document.documentElement.setAttribute('data-theme',t);}catch(e){}})();</script>
<style>%%CSS%%</style>
</head>
<body>
<a class="skip" href="#main">跳到主要內容</a>
<nav class="topnav" aria-label="章節導覽">
  <span class="brand">☕ JAVA共學趣</span>
  <div class="nav-links">%%NAV%%</div>
  <div class="nav-actions">
    <button type="button" class="icon-btn" id="themeBtn" aria-label="切換深色／淺色模式" title="切換深色／淺色模式">◐</button>
    <button type="button" class="icon-btn" id="printBtn" aria-label="列印或另存 PDF" title="列印或另存 PDF">⎙</button>
  </div>
</nav>

<header class="hero">
  <div class="hero-inner">
    <span class="hero-eyebrow">%%DAY%%PPTX → 心智圖 × 深入淺出 JAVA 教學</span>
    <h1>%%TITLE%%</h1>
    <p class="hero-deck">%%DECK%%</p>
    <p class="hero-meta">%%META%%</p>
    <div class="stats">%%STATS%%</div>
    <div class="hero-actions"><a class="hero-btn" href="#mindmap">🧠 打開心智圖</a><a class="hero-btn ghost" href="#quiz">✅ 直接測驗</a>%%DL%%</div>
  </div>
</header>

<main id="main">
<section id="overview" class="section">
  <div class="section-head"><span class="eyebrow">OVERVIEW</span><h2>⚡ 30 秒速記：這份簡報在講什麼？</h2>
  <p>每張卡片是一個觀念的一句話重點，點下去直接跳到深入解析。</p></div>
  <div class="recap-grid">%%RECAP%%</div>
  <div class="roadmap-card">
    <div class="roadmap-head"><h3>🗺️ 學習路徑與進度</h3><div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span id="progressBar"></span></div><span id="progressText" class="muted">0%</span></div>
    <ol class="roadmap">%%ROADMAP%%</ol>
  </div>
</section>

<section id="mindmap" class="section">
  <div class="section-head"><span class="eyebrow">MIND MAP</span><h2>🧠 互動心智圖</h2>
  <p>「簡報架構」依投影片的字級與縮排自動還原階層；「Java 觀念」把投影片背後的知識點分類整理。點節點可展開／收合，點有 ↗ 的節點跳到對應段落。</p></div>
  <div class="mm-card" id="mmCard">
    <div class="mm-toolbar">
      <div class="seg" role="tablist" aria-label="心智圖切換">
        <button type="button" role="tab" class="seg-btn active" data-map="deck" aria-selected="true">📑 簡報架構</button>
        <button type="button" role="tab" class="seg-btn" data-map="concept" aria-selected="false">🧩 Java 觀念</button>
      </div>
      <div class="mm-tools">
        <button type="button" class="tool" data-act="expand" title="全部展開">⊕ 展開</button>
        <button type="button" class="tool" data-act="collapse" title="收合到第一層">⊖ 收合</button>
        <button type="button" class="tool" data-act="zoomout" title="縮小" aria-label="縮小">－</button>
        <button type="button" class="tool" data-act="zoomin" title="放大" aria-label="放大">＋</button>
        <button type="button" class="tool" data-act="fit" title="符合畫面">⤢ 置中</button>
        <button type="button" class="tool" data-act="svg" title="下載 SVG">SVG</button>
        <button type="button" class="tool" data-act="png" title="下載 PNG">PNG</button>
        <button type="button" class="tool" data-act="full" title="全螢幕">⛶</button>
      </div>
    </div>
    <div class="mm-stage">
      <div class="mm-host" data-map="deck"><svg class="mm-svg" role="img" aria-label="簡報架構心智圖"><g class="vp"></g></svg></div>
      <div class="mm-host" data-map="concept" hidden><svg class="mm-svg" role="img" aria-label="Java 觀念心智圖"><g class="vp"></g></svg></div>
    </div>
    <p class="mm-hint">🖱 拖曳平移 · Ctrl＋滾輪（或觸控雙指）縮放 · 點數字圓圈展開／收合，有 ↗ 的節點再點一次跳到解說 · 鍵盤 Tab 選取、Enter 操作、←→ 收合</p>
  </div>
</section>

<section id="slides" class="section">
  <div class="section-head"><span class="eyebrow">SLIDE BY SLIDE</span><h2>📑 逐頁精講</h2>
  <p>左邊是投影片原文架構，右邊是白話導讀與對應觀念；點觀念標籤即可跳到深入解析。</p></div>
  %%SLIDES%%
</section>

<section id="concepts" class="section">
  <div class="section-head"><span class="eyebrow">DEEP DIVE</span><h2>🔬 觀念深潛：深入淺出專業解析</h2>
  <p>每個觀念都有「白話比喻 → 專業解析 → 流程圖 → 可執行範例逐行解說 → 常見陷阱 → 1Z0-830 考點」，由淺入深一次學完整。</p></div>
  %%TOPICS%%
</section>
%%PRACTICE%%
<section id="quiz" class="section">
  <div class="section-head"><span class="eyebrow">SELF CHECK</span><h2>✅ 自我檢測（共 %%QTOTAL%% 題）</h2>
  <p>點選答案立即看解析；作答紀錄會保存在這台電腦的瀏覽器中。</p></div>
  <div class="quiz-bar"><span id="quizScore">已作答 0 / %%QTOTAL%% · 答對 0</span><button type="button" class="chip-btn" id="quizReset">重新作答</button></div>
  <div class="quiz-list">%%QUIZ%%</div>
</section>

<section id="glossary" class="section">
  <div class="section-head"><span class="eyebrow">GLOSSARY</span><h2>📖 中英術語對照</h2></div>
  <div class="tbl-wrap"><table class="data-tbl terms"><thead><tr><th>英文</th><th>中文</th><th>說明</th><th>對應觀念</th></tr></thead><tbody>%%TERMS%%</tbody></table></div>
</section>
</main>

<footer class="foot">由 <strong>JAVA共學趣 Portable 自動化中心</strong> 依 PPTX 自動產生 · 知識庫可於 <code>java_teaching_kb.py</code> 擴充 · © %%YEAR%%</footer>
<button type="button" class="to-top" id="toTop" aria-label="回到頂端">↑</button>
<script type="application/json" id="tut-data">%%DATA%%</script>
<script>%%JS%%</script>
</body>
</html>"""

CSS = r"""
:root{--bg:#eef3f8;--grid:rgba(3,105,161,.055);--surface:rgba(255,255,255,.84);--solid:#fff;--surface-2:#f5f8fc;--border:rgba(15,23,42,.1);--border-2:rgba(15,23,42,.17);
--text:#0f172a;--muted:#475569;--faint:#64748b;--accent:#0369a1;--accent-2:#0284c7;--soft:rgba(2,132,199,.09);--line:rgba(2,132,199,.35);
--ok:#15803d;--ok-soft:rgba(21,128,61,.1);--bad:#b91c1c;--bad-soft:rgba(185,28,28,.09);--warn:#b45309;--warn-soft:rgba(180,83,9,.09);
--code-bg:#0b1220;--shadow:0 1px 2px rgba(15,23,42,.05),0 10px 30px rgba(15,23,42,.06);--radius:16px;
--font:"Microsoft JhengHei","PingFang TC","Noto Sans TC","Segoe UI",system-ui,sans-serif;--mono:"JetBrains Mono","Cascadia Code",Consolas,"Courier New",monospace}
[data-theme=dark]{--bg:#070d19;--grid:rgba(56,189,248,.045);--surface:rgba(15,23,42,.74);--solid:#0f172a;--surface-2:#101b2e;--border:rgba(148,163,184,.14);--border-2:rgba(148,163,184,.26);
--text:#e2e8f0;--muted:#9fb0c6;--faint:#7c8ba1;--accent:#38bdf8;--accent-2:#7dd3fc;--soft:rgba(56,189,248,.11);--line:rgba(56,189,248,.42);
--ok:#4ade80;--ok-soft:rgba(74,222,128,.11);--bad:#f87171;--bad-soft:rgba(248,113,113,.11);--warn:#fbbf24;--warn-soft:rgba(251,191,36,.1);
--code-bg:#050a14;--shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px rgba(0,0,0,.35)}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:72px}
body{margin:0;font:15.5px/1.75 var(--font);color:var(--text);background-color:var(--bg);
background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:28px 28px}
a{color:var(--accent)}
code{font-family:var(--mono);font-size:.9em;background:var(--soft);padding:.08em .38em;border-radius:6px;font-variant-ligatures:none;font-feature-settings:"liga" 0,"calt" 0}
.skip{position:absolute;left:-999px;top:8px;background:var(--accent);color:#fff;padding:8px 12px;border-radius:8px;z-index:99}
.skip:focus{left:8px}
.muted{color:var(--faint)}
:focus-visible{outline:2.5px solid var(--accent-2);outline-offset:2px}
/* nav */
.topnav{position:sticky;top:0;z-index:40;display:flex;align-items:center;gap:14px;padding:10px 20px;background:var(--surface);
backdrop-filter:blur(14px) saturate(1.4);-webkit-backdrop-filter:blur(14px) saturate(1.4);border-bottom:1px solid var(--border)}
.brand{font-weight:800;letter-spacing:.02em;white-space:nowrap}
.nav-links{display:flex;gap:4px;overflow-x:auto;flex:1;scrollbar-width:none}
.nav-links::-webkit-scrollbar{display:none}
.nav-links a{white-space:nowrap;text-decoration:none;color:var(--muted);font-weight:600;font-size:14px;padding:6px 11px;border-radius:999px}
.nav-links a:hover,.nav-links a.active{color:var(--accent);background:var(--soft)}
.nav-actions{display:flex;gap:6px}
.icon-btn{width:34px;height:34px;border-radius:10px;border:1px solid var(--border-2);background:var(--solid);color:var(--text);cursor:pointer;font-size:16px}
/* hero */
.hero{color:#fff;background:radial-gradient(900px 380px at 8% -20%,rgba(56,189,248,.32),transparent 70%),radial-gradient(700px 300px at 100% 120%,rgba(2,132,199,.35),transparent 70%),linear-gradient(135deg,#0b1220 0%,#0c2742 55%,#075985 100%);border-bottom:3px solid #38bdf8}
.hero-inner{max-width:1180px;margin:0 auto;padding:44px 22px 36px}
.hero-eyebrow{display:inline-block;font-size:12px;letter-spacing:.14em;font-weight:700;color:#7dd3fc;background:rgba(56,189,248,.12);border:1px solid rgba(125,211,252,.3);padding:4px 12px;border-radius:999px}
.hero h1{margin:14px 0 6px;font-size:clamp(24px,3.6vw,38px);line-height:1.3;letter-spacing:.01em}
.hero-deck{margin:0;color:#bae6fd;font-weight:600;font-size:17px}
.hero-meta{margin:6px 0 0;color:#94a3b8;font-size:13.5px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-top:22px}
.stat{background:rgba(255,255,255,.06);border:1px solid rgba(148,197,255,.18);border-radius:14px;padding:12px 14px;backdrop-filter:blur(6px)}
.stat .num{display:block;font-size:28px;font-weight:800;color:#e0f2fe;line-height:1.1;font-variant-numeric:tabular-nums}
.stat .lbl{font-size:12.5px;color:#9fb6cc}
.hero-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.hero-btn{display:inline-flex;align-items:center;gap:6px;text-decoration:none;font-weight:700;font-size:14px;color:#0b1220;background:#7dd3fc;padding:9px 16px;border-radius:12px}
.hero-btn.ghost{background:transparent;color:#e0f2fe;border:1px solid rgba(186,230,253,.45)}
/* sections */
main{max-width:1180px;margin:0 auto;padding:8px 22px 40px}
.section{padding-top:34px}
.section-head{margin-bottom:16px}
.eyebrow{display:inline-block;font-size:11.5px;letter-spacing:.16em;font-weight:800;color:var(--accent)}
.section-head h2{margin:4px 0 6px;font-size:clamp(21px,2.6vw,27px);line-height:1.35}
.section-head p{margin:0;color:var(--muted);max-width:860px}
.card,.slide-card,.topic,.mm-card,.roadmap-card,.quiz-card,.practice{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);box-shadow:var(--shadow);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
/* recap */
.recap-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.recap{display:flex;flex-direction:column;gap:4px;text-decoration:none;color:var(--text);background:var(--surface);border:1px solid var(--border);border-left:4px solid var(--accent);border-radius:14px;padding:13px 15px;box-shadow:var(--shadow);transition:transform .15s,border-color .15s}
.recap:hover{transform:translateY(-2px);border-color:var(--line)}
.recap-cat{font-size:18px}
.recap strong{font-size:15px;line-height:1.45}
.recap span:last-child{font-size:13.5px;color:var(--muted);line-height:1.6}
.roadmap-card{margin-top:16px;padding:16px 18px}
.roadmap-head{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.roadmap-head h3{margin:0;font-size:17px}
.progress{flex:1;min-width:160px;height:10px;background:var(--surface-2);border:1px solid var(--border);border-radius:999px;overflow:hidden}
.progress span{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),#38bdf8);transition:width .3s}
.roadmap{margin:12px 0 0;padding:0;list-style:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:8px;counter-reset:rm}
.roadmap li{display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:12px;background:var(--surface-2);counter-increment:rm}
.roadmap li::before{content:counter(rm,decimal-leading-zero);font:700 12px var(--mono);color:var(--faint)}
.roadmap label{display:flex;align-items:center;gap:8px;flex:1;min-width:0;cursor:pointer}
.roadmap input{width:17px;height:17px;accent-color:var(--accent)}
.rm-title{font-weight:600;font-size:14px}
.roadmap li.done .rm-title{color:var(--faint);text-decoration:line-through}
.rm-go{font-size:12.5px;white-space:nowrap;text-decoration:none;font-weight:700}
.badge{font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;white-space:nowrap}
.badge.core{color:#fff;background:var(--accent)}
.badge.ext{color:var(--warn);background:var(--warn-soft);border:1px dashed currentColor}
/* mind map */
.mm-card{padding:12px}
.mm-toolbar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.seg{display:inline-flex;background:var(--surface-2);border:1px solid var(--border);border-radius:12px;padding:3px}
.seg-btn{border:0;background:transparent;color:var(--muted);font:700 13.5px var(--font);padding:7px 13px;border-radius:9px;cursor:pointer}
.seg-btn.active{background:var(--accent);color:#fff}
.mm-tools{display:flex;gap:6px;flex-wrap:wrap}
.tool{border:1px solid var(--border-2);background:var(--solid);color:var(--text);font:600 13px var(--font);padding:6px 10px;border-radius:9px;cursor:pointer;min-width:34px}
.tool:hover{border-color:var(--accent);color:var(--accent)}
.mm-stage{position:relative;height:clamp(420px,68vh,700px);border-radius:12px;border:1px solid var(--border);overflow:hidden;
background:var(--solid);background-image:radial-gradient(var(--grid) 1.2px,transparent 1.2px);background-size:22px 22px}
.mm-host{position:absolute;inset:0}
.mm-host[hidden]{display:none}
.mm-svg{width:100%;height:100%;display:block;touch-action:none;cursor:grab;user-select:none}
.mm-svg.dragging{cursor:grabbing}
.mm-node{cursor:pointer}
.mm-node:focus{outline:none}
.mm-node:focus-visible .mm-box,.mm-node:hover .mm-box{filter:brightness(1.06);stroke-width:2.6px}
.mm-node.flash .mm-box{animation:flash 1.2s ease 2}
@keyframes flash{50%{stroke-width:5px}}
.mm-hint{margin:8px 2px 0;font-size:12.5px;color:var(--faint)}
.mm-card:fullscreen{padding:14px;background:var(--bg);display:flex;flex-direction:column}
.mm-card:fullscreen .mm-stage{flex:1;height:auto}
/* slide cards */
.slide-card{padding:18px 20px;margin-bottom:16px}
.slide-head h3{margin:2px 0 8px;font-size:21px;line-height:1.4}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{display:inline-block;font-size:12.5px;font-weight:700;text-decoration:none;padding:3px 10px;border-radius:999px;border:1px solid var(--line);color:var(--accent);background:var(--soft)}
.chip.ext{border-style:dashed;color:var(--warn);border-color:currentColor;background:var(--warn-soft)}
.chip.sm{font-size:11.5px;padding:2px 8px}
.slide-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:18px;margin-top:14px}
.slide-grid>*{min-width:0;max-width:100%}
.slide-grid h4,.block h4{margin:0 0 8px;font-size:14.5px;color:var(--muted);letter-spacing:.02em}
.outline ul{margin:0;padding-left:20px}
.outline>ul{padding-left:2px;list-style:none}
.outline>ul>li{margin-bottom:8px;padding:8px 12px;border-left:3px solid var(--accent);background:var(--surface-2);border-radius:0 10px 10px 0;font-weight:700}
.outline>ul>li ul{font-weight:500;margin-top:4px}
.outline li li{margin:3px 0;color:var(--text)}
.outline li li::marker{color:var(--accent)}
.slide-guide{background:var(--soft);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.slide-imgs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.slide-imgs img{max-width:100%;max-height:200px;border-radius:10px;border:1px solid var(--border);background:#0b1220}
.learn{margin:0 0 8px;font-size:14px}
.guide{margin:0;padding-left:18px;font-size:14px}
.guide li{margin-bottom:6px}
.notes{margin-top:12px;font-size:14px;color:var(--muted)}
.notes summary{cursor:pointer;font-weight:700}
.tbl-wrap{overflow-x:auto;margin:10px 0;border:1px solid var(--border);border-radius:12px}
.data-tbl{width:100%;border-collapse:collapse;font-size:14px;background:var(--solid)}
.data-tbl th,.data-tbl td{padding:8px 12px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}
.data-tbl thead th{background:var(--surface-2);color:var(--muted);font-weight:800}
/* topics */
.topic{padding:20px 22px;margin-bottom:18px}
.topic-meta{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:12.5px}
.cat{font-weight:800;color:var(--accent)}
.where{color:var(--faint)}
.topic h3{margin:8px 0 0;font-size:23px;line-height:1.35;display:flex;gap:10px;align-items:baseline}
.tnum{font:800 15px var(--mono);color:var(--accent);background:var(--soft);padding:2px 8px;border-radius:8px}
.en{margin:2px 0 0;color:var(--faint);font-size:13.5px;letter-spacing:.03em}
.lead{margin:10px 0 0;font-size:16.5px;font-weight:600;padding:10px 14px;border-radius:12px;background:var(--surface-2);border:1px solid var(--border)}
.topic-body{display:flex;flex-direction:column;gap:14px;margin-top:16px}
.block{min-width:0}
.block.plain{background:linear-gradient(135deg,var(--soft),transparent);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.block.plain p{margin:0;font-size:15.5px}
.pro{margin:0;padding-left:20px}
.pro li{margin-bottom:6px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}
.two>*{min-width:0;max-width:100%}
.block.warn,.block.exam{border-radius:14px;padding:12px 16px}
.block.warn{background:var(--warn-soft);border:1px solid color-mix(in srgb,var(--warn) 35%,transparent)}
.block.exam{background:var(--ok-soft);border:1px solid color-mix(in srgb,var(--ok) 35%,transparent)}
.block.warn ul,.block.exam ul{margin:0;padding-left:18px;font-size:14.5px}
.flow{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 30px}
.flow li{position:relative;display:flex;align-items:center;gap:8px;background:var(--solid);border:1.5px solid var(--line);border-radius:12px;padding:8px 12px;font-size:14px;font-weight:600;max-width:100%}
.flow li:not(:last-child)::after{content:"➜";position:absolute;right:-23px;top:50%;transform:translateY(-50%);color:var(--accent);font-size:15px}
.fn{flex:none;width:22px;height:22px;border-radius:50%;background:var(--accent);color:#fff;font:800 12px/22px var(--mono);text-align:center}
.uml{display:inline-block;min-width:260px;max-width:100%;border:2px solid var(--accent);border-radius:10px;overflow:hidden;font:13.5px/1.7 var(--mono);background:var(--solid)}
.uml-name{background:var(--accent);color:#fff;text-align:center;font-weight:800;padding:6px 12px}
.uml-sec{padding:6px 12px;border-top:2px solid var(--accent)}
.uml-sec:empty{min-height:12px}
/* code */
.code{margin:0;border-radius:14px;overflow:hidden;border:1px solid #1e293b;background:var(--code-bg)}
.code figcaption{display:flex;align-items:center;gap:8px;padding:8px 12px;background:#0f1b2e;color:#cbd5e1;font-size:13px}
.code .file{font:700 13px var(--mono);color:#7dd3fc}
.code .sp{flex:1}
.chip-btn{border:1px solid rgba(148,163,184,.35);background:transparent;color:inherit;font:600 12.5px var(--font);padding:4px 10px;border-radius:8px;cursor:pointer}
.chip-btn:hover{border-color:#38bdf8;color:#7dd3fc}
.chip-btn[aria-pressed=false]{opacity:.6}
.code-body{overflow-x:auto}
.code table{border-collapse:collapse;width:100%;font:13.5px/1.65 var(--mono);color:#e2e8f0;font-variant-ligatures:none;font-feature-settings:"liga" 0,"calt" 0;tab-size:4;-moz-tab-size:4}
.code td{padding:0 12px;vertical-align:top}
.code td.ln{width:1%;text-align:right;color:#475569;user-select:none;padding-right:10px;border-right:1px solid #1e293b}
.code td.src code{background:none;padding:0;white-space:pre;font-size:inherit;color:inherit}
.code tr:first-child td{padding-top:10px}
.code tr:last-child td{padding-bottom:10px}
.ln-note{margin:2px 0 6px;padding:6px 10px;background:rgba(56,189,248,.09);border-left:3px solid #38bdf8;border-radius:0 8px 8px 0;font:13px/1.6 var(--font);color:#cfe3f5;white-space:normal}
.ln-note code{background:rgba(148,163,184,.16);color:#e2e8f0}
.ln-tag{display:inline-block;font:700 11px var(--mono);color:#0b1220;background:#7dd3fc;padding:0 6px;border-radius:6px;margin-right:6px}
.code.hide-notes .note-row{display:none}
.t-k{color:#38bdf8;font-weight:600}.t-t{color:#5eead4}.t-s{color:#fcd34d}.t-n{color:#fdba74}.t-c{color:#7c8ba1;font-style:italic}.t-a{color:#f9a8d4}
/* practice */
.practice{margin-bottom:12px;overflow:hidden}
.practice summary{display:flex;align-items:center;gap:10px;flex-wrap:wrap;cursor:pointer;padding:12px 16px;font-weight:700}
.practice summary .file{font-family:var(--mono);color:var(--accent)}
.practice .code{border-radius:0;border-left:0;border-right:0;border-bottom:0}
/* quiz */
.quiz-bar{position:sticky;top:58px;z-index:5;display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 14px;margin-bottom:12px;background:var(--surface);border:1px solid var(--border);border-radius:12px;backdrop-filter:blur(12px);font-weight:700}
.quiz-bar .chip-btn{border-color:var(--border-2);color:var(--text)}
.quiz-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,520px),1fr));gap:12px}
.quiz-card{padding:14px 16px}
.quiz-meta{font-size:12.5px;font-weight:700;color:var(--faint)}
.quiz-meta a{text-decoration:none}
.quiz-q{margin:6px 0 10px;font-weight:700;font-size:15.5px}
.quiz-opts{display:flex;flex-direction:column;gap:7px}
.opt{display:flex;gap:10px;align-items:flex-start;text-align:left;width:100%;border:1.5px solid var(--border-2);background:var(--solid);color:var(--text);font:500 14.5px/1.55 var(--font);padding:8px 12px;border-radius:11px;cursor:pointer}
.opt:hover:not([disabled]){border-color:var(--accent)}
.opt-key{flex:none;width:22px;height:22px;border-radius:7px;background:var(--surface-2);border:1px solid var(--border-2);font:800 12px/20px var(--mono);text-align:center}
.opt.correct{border-color:var(--ok);background:var(--ok-soft)}
.opt.wrong{border-color:var(--bad);background:var(--bad-soft)}
.opt[disabled]{cursor:default}
.quiz-explain{margin-top:10px;padding:9px 12px;border-radius:10px;background:var(--surface-2);border:1px solid var(--border);font-size:14px}
.quiz-card.is-right .verdict{color:var(--ok)}.quiz-card.is-wrong .verdict{color:var(--bad)}
.terms td:first-child{white-space:nowrap}
.foot{text-align:center;color:var(--faint);font-size:13px;padding:26px 16px 40px}
.to-top{position:fixed;right:18px;bottom:18px;width:42px;height:42px;border-radius:50%;border:1px solid var(--border-2);background:var(--solid);color:var(--accent);font-size:18px;font-weight:800;cursor:pointer;box-shadow:var(--shadow);opacity:0;pointer-events:none;transition:opacity .2s}
.to-top.show{opacity:1;pointer-events:auto}
@media (max-width:860px){.slide-grid,.two{grid-template-columns:minmax(0,1fr)}.topnav{flex-wrap:wrap;gap:8px;padding:8px 12px}.nav-links{order:3;flex-basis:100%}.brand{flex:1}}
@media (max-width:520px){main,.hero-inner{padding-left:14px;padding-right:14px}.topic,.slide-card{padding:16px 14px}.flow{flex-direction:column;gap:22px}.flow li:not(:last-child)::after{content:"⬇";right:auto;left:22px;top:auto;bottom:-21px;transform:none}.roadmap{grid-template-columns:1fr}}
@media print{.topnav,.mm-tools,.hero-actions,.to-top,.chip-btn,.quiz-bar,.mm-hint,.seg{display:none!important}
body{background:#fff}.hero{color:#000;background:#fff;border-bottom:2px solid #0369a1}.hero *{color:#000!important}.stat{border-color:#cbd5e1}
.slide-card,.topic,.quiz-card,.recap{break-inside:avoid;box-shadow:none}.mm-stage{height:520px}.mm-host[hidden]{display:none}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important;animation:none!important}}
"""

JS = r"""
(function(){
'use strict';
var DATA=JSON.parse(document.getElementById('tut-data').textContent);
var KEY='javaings-tut-'+DATA.slug;
var root=document.documentElement;
function store(k,v){try{if(v===undefined){return JSON.parse(localStorage.getItem(KEY+'-'+k)||'null');}localStorage.setItem(KEY+'-'+k,JSON.stringify(v));}catch(e){return null;}}

/* ---------- theme / print / to-top ---------- */
document.getElementById('themeBtn').addEventListener('click',function(){
  var t=root.getAttribute('data-theme')==='dark'?'light':'dark';root.setAttribute('data-theme',t);
  try{localStorage.setItem('javaings-theme',t);}catch(e){}
  document.dispatchEvent(new CustomEvent('themechange'));
});
document.getElementById('printBtn').addEventListener('click',function(){window.print();});
var toTop=document.getElementById('toTop');
toTop.addEventListener('click',function(){window.scrollTo({top:0});});
window.addEventListener('scroll',function(){toTop.classList.toggle('show',window.scrollY>700);},{passive:true});

/* ---------- nav highlight ---------- */
var navLinks=[].slice.call(document.querySelectorAll('.nav-links a'));
if('IntersectionObserver' in window){
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){navLinks.forEach(function(a){a.classList.toggle('active',a.dataset.nav===e.target.id);});}});},{rootMargin:'-40% 0px -55% 0px'});
  navLinks.forEach(function(a){var s=document.getElementById(a.dataset.nav);if(s)io.observe(s);});
}

/* ---------- code: copy + notes toggle ---------- */
document.querySelectorAll('figure.code').forEach(function(fig){
  var raw=fig.querySelector('pre.raw').textContent;
  fig.querySelector('.copy-code').addEventListener('click',function(ev){
    var btn=ev.currentTarget;
    function done(){btn.textContent='已複製 ✓';setTimeout(function(){btn.textContent='複製';},1500);}
    if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(raw).then(done,fallback);}else{fallback();}
    function fallback(){var ta=document.createElement('textarea');ta.value=raw;document.body.appendChild(ta);ta.select();try{document.execCommand('copy');done();}catch(e){}ta.remove();}
  });
  var tg=fig.querySelector('.toggle-notes');
  if(!fig.querySelector('.note-row')){tg.remove();return;}
  tg.addEventListener('click',function(){var on=tg.getAttribute('aria-pressed')!=='true';tg.setAttribute('aria-pressed',String(on));fig.classList.toggle('hide-notes',!on);});
});

/* ---------- roadmap progress ---------- */
var done=store('done')||{};
var boxes=[].slice.call(document.querySelectorAll('.roadmap input[type=checkbox]'));
function updProgress(){
  var n=boxes.filter(function(b){return b.checked;}).length,p=boxes.length?Math.round(n*100/boxes.length):0;
  document.getElementById('progressBar').style.width=p+'%';
  document.getElementById('progressText').textContent=p+'%（'+n+' / '+boxes.length+'）';
  document.querySelector('.progress').setAttribute('aria-valuenow',p);
}
boxes.forEach(function(b){b.checked=!!done[b.dataset.topic];b.closest('li').classList.toggle('done',b.checked);
  b.addEventListener('change',function(){done[b.dataset.topic]=b.checked;store('done',done);b.closest('li').classList.toggle('done',b.checked);updProgress();});});
updProgress();

/* ---------- quiz ---------- */
var answers=store('quiz')||{};
var cards=[].slice.call(document.querySelectorAll('.quiz-card'));
function applyAnswer(card,i,silent){
  var ans=+card.dataset.answer,opts=card.querySelectorAll('.opt');
  opts.forEach(function(o,k){o.disabled=true;if(k===ans)o.classList.add('correct');if(k===i&&i!==ans)o.classList.add('wrong');});
  card.classList.add(i===ans?'is-right':'is-wrong');
  card.querySelector('.verdict').textContent=i===ans?'✅ 答對了！':'❌ 再想想：';
  card.querySelector('.quiz-explain').hidden=false;
}
function updScore(){
  var a=0,r=0;cards.forEach(function(c){var v=answers[c.dataset.q];if(v!==undefined&&v!==null){a++;if(+v===+c.dataset.answer)r++;}});
  document.getElementById('quizScore').textContent='已作答 '+a+' / '+cards.length+' · 答對 '+r+(a===cards.length&&a?'（'+Math.round(r*100/a)+' 分）':'');
}
cards.forEach(function(c){
  var prev=answers[c.dataset.q];if(prev!==undefined&&prev!==null)applyAnswer(c,+prev,true);
  c.querySelectorAll('.opt').forEach(function(o){o.addEventListener('click',function(){var i=+o.dataset.i;answers[c.dataset.q]=i;store('quiz',answers);applyAnswer(c,i);updScore();});});
});
document.getElementById('quizReset').addEventListener('click',function(){
  answers={};store('quiz',answers);
  cards.forEach(function(c){c.classList.remove('is-right','is-wrong');c.querySelector('.quiz-explain').hidden=true;c.querySelectorAll('.opt').forEach(function(o){o.disabled=false;o.classList.remove('correct','wrong');});});
  updScore();
});
updScore();

/* ---------- mind map ---------- */
var SVGNS='http://www.w3.org/2000/svg';
var PAL_L=['#0369a1','#0f766e','#b45309','#be123c','#15803d','#0e7490','#c2410c','#475569'];
var PAL_D=['#38bdf8','#2dd4bf','#fbbf24','#fb7185','#4ade80','#22d3ee','#fb923c','#94a3b8'];
var FONT=getComputedStyle(document.body).fontFamily;
var measureCtx=document.createElement('canvas').getContext('2d');
function cssv(n){return getComputedStyle(root).getPropertyValue(n).trim();}
function escx(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
var TOKRE=/[\u2E80-\u9FFF\uF900-\uFAFF\uFF00-\uFFEF\u3000-\u303F]|[^\s\u2E80-\u9FFF\uF900-\uFAFF\uFF00-\uFFEF\u3000-\u303F]+|\s+/g;
function wrap(text,maxW,font){
  measureCtx.font=font;var toks=String(text).match(TOKRE)||[''],lines=[],cur='';
  toks.forEach(function(tk){
    var test=cur+tk;
    if(measureCtx.measureText(test).width<=maxW||!cur.trim()){
      if(measureCtx.measureText(test).width>maxW&&!cur.trim()){ // 單一 token 過長：逐字切
        tk.split('').forEach(function(ch){if(measureCtx.measureText(cur+ch).width>maxW&&cur){lines.push(cur);cur=ch;}else{cur+=ch;}});
      }else{cur=test;}
    }else{lines.push(cur.replace(/\s+$/,''));cur=tk.replace(/^\s+/,'');}
  });
  if(cur.trim()||!lines.length)lines.push(cur.replace(/\s+$/,''));
  return lines;
}
var STYLE=[
  {fs:18,fw:800,maxW:250,px:20,py:13,lh:1.4,rx:16},
  {fs:15,fw:700,maxW:220,px:15,py:9,lh:1.42,rx:12},
  {fs:13.5,fw:600,maxW:230,px:12,py:7,lh:1.45,rx:9},
  {fs:13,fw:500,maxW:240,px:11,py:6,lh:1.45,rx:8}
];
function st(d){return STYLE[Math.min(d,3)];}

function MindMap(host,tree){
  this.host=host;this.svg=host.querySelector('svg');this.vp=this.svg.querySelector('g.vp');
  this.tree=tree;this.collapsed={};this.t={x:0,y:0,k:1};this.ready=false;
  var idx={};(function walk(n,d,ci,p){n.depth=d;n.ci=ci;n.parent=p;idx[n.id]=n;(n.children||[]).forEach(function(c,i){walk(c,d+1,d===0?i:ci,n);});})(tree,0,0,null);
  this.idx=idx;this.bind();
}
MindMap.prototype.visibleKids=function(n){return this.collapsed[n.id]?[]:(n.children||[]);};
MindMap.prototype.measure=function(n){
  var s=st(n.depth),font=s.fw+' '+s.fs+'px '+FONT;
  n.lines=wrap(n.text+(n.target?'  ↗':''),s.maxW,font);
  measureCtx.font=font;var w=0;n.lines.forEach(function(l){w=Math.max(w,measureCtx.measureText(l).width);});
  n.subLines=[];
  if(n.sub){var sf='600 12px '+FONT;n.subLines=wrap(n.sub,s.maxW,sf);measureCtx.font=sf;n.subLines.forEach(function(l){w=Math.max(w,measureCtx.measureText(l).width);});}
  n.w=Math.ceil(w+s.px*2);n.h=Math.ceil(n.lines.length*s.fs*s.lh+(n.subLines.length?n.subLines.length*17+4:0)+s.py*2);
};
MindMap.prototype.layout=function(){
  var self=this;
  (function m(n){self.measure(n);self.visibleKids(n).forEach(m);})(this.tree);
  function gapV(n){return n.depth===0?26:n.depth===1?12:8;}
  function gapH(n){return n.depth===0?60:n.depth===1?42:32;}
  function sh(n){var k=self.visibleKids(n);if(!k.length){n.sh=n.h;return n.sh;}var t=0;k.forEach(function(c){t+=sh(c);});t+=gapV(n)*(k.length-1);n.sh=Math.max(n.h,t);return n.sh;}
  sh(this.tree);
  var r=this.tree;r.x=0;r.y=0;r.side=0;
  var kids=this.visibleKids(r),right=[],left=[];
  if(this.mode==='right'){right=kids.slice();}
  else if(kids.length<=3){var h=Math.ceil(kids.length/2);right=kids.slice(0,h);left=kids.slice(h);}
  else{var tot=0;kids.forEach(function(c){tot+=c.sh+gapV(r);});var acc=0;kids.forEach(function(c){if(acc<tot/2||!right.length){right.push(c);acc+=c.sh+gapV(r);}else left.push(c);});}
  function place(n,side,xIn,yc){
    n.side=side;n.x=side>0?xIn+n.w/2:xIn-n.w/2;n.y=yc;
    var k=self.visibleKids(n);if(!k.length)return;
    var tot=0;k.forEach(function(c){tot+=c.sh;});tot+=gapV(n)*(k.length-1);
    var y=yc-tot/2,xn=side>0?n.x+n.w/2+gapH(n):n.x-n.w/2-gapH(n);
    k.forEach(function(c){place(c,side,xn,y+c.sh/2);y+=c.sh+gapV(n);});
  }
  [[right,1],[left,-1]].forEach(function(pair){
    var arr=pair[0],side=pair[1];if(!arr.length)return;
    var tot=0;arr.forEach(function(c){tot+=c.sh;});tot+=gapV(r)*(arr.length-1);
    var y=-tot/2,xn=side>0?r.w/2+gapH(r):-r.w/2-gapH(r);
    arr.forEach(function(c){place(c,side,xn,y+c.sh/2);y+=c.sh+gapV(r);});
  });
};
MindMap.prototype.colors=function(){
  var dark=root.getAttribute('data-theme')==='dark';
  return {pal:dark?PAL_D:PAL_L,rootFill:dark?'#0369a1':'#0c4a6e',surface:cssv('--solid')||'#fff',text:cssv('--text')||'#0f172a',muted:cssv('--faint')||'#64748b',dark:dark};
};
MindMap.prototype.draw=function(forExport){
  var self=this,C=this.colors(),edges=[],nodes=[];
  function col(n){return C.pal[n.ci%C.pal.length];}
  (function walk(n){
    self.visibleKids(n).forEach(function(c){
      var side=c.side,x1=n.depth===0?n.x+side*(n.w/2-8):n.x+side*n.w/2,y1=n.y,x2=c.x-side*c.w/2,y2=c.y,dx=Math.abs(x2-x1)*0.55;
      var sw=n.depth===0?3.2:n.depth===1?2.2:1.6;
      edges.push('<path d="M'+x1.toFixed(1)+' '+y1.toFixed(1)+' C'+(x1+side*dx).toFixed(1)+' '+y1.toFixed(1)+' '+(x2-side*dx).toFixed(1)+' '+y2.toFixed(1)+' '+x2.toFixed(1)+' '+y2.toFixed(1)+'" fill="none" stroke="'+col(c)+'" stroke-width="'+sw+'" stroke-linecap="round" opacity="0.9"/>');
      walk(c);
    });
  })(this.tree);
  Object.keys(this.idx).forEach(function(k){
    var n=self.idx[k];if(n.x===undefined||!self.isVisible(n))return;
    var s=st(n.depth),x=n.x-n.w/2,y=n.y-n.h/2,c=col(n),fill,stroke,tc,dash='';
    if(n.depth===0){fill=C.rootFill;stroke=C.dark?'#7dd3fc':'#38bdf8';tc='#ffffff';}
    else if(n.depth===1){fill=c;stroke=c;tc='#ffffff';}
    else{fill=C.surface;stroke=c;tc=C.text;if(n.kind==='ext')dash=' stroke-dasharray="5 4"';}
    var g='<g class="mm-node" data-id="'+n.id+'"'+(forExport?'':' tabindex="0" role="button" aria-label="'+escx(n.text)+(n.children&&n.children.length?'（'+(self.collapsed[n.id]?'已收合':'已展開')+'）':'')+'"')+'>';
    g+='<rect class="mm-box" x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+n.w+'" height="'+n.h+'" rx="'+s.rx+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+(n.depth===0?2.5:1.6)+'"'+dash+'/>';
    var ty=y+s.py+s.fs*0.9;
    n.lines.forEach(function(l,i){g+='<text x="'+n.x.toFixed(1)+'" y="'+(ty+i*s.fs*s.lh).toFixed(1)+'" text-anchor="middle" font-family="'+escx(FONT)+'" font-size="'+s.fs+'" font-weight="'+s.fw+'" fill="'+tc+'">'+escx(l)+'</text>';});
    if(n.subLines.length){var sy=ty+n.lines.length*s.fs*s.lh+2;n.subLines.forEach(function(l,i){g+='<text x="'+n.x.toFixed(1)+'" y="'+(sy+i*17).toFixed(1)+'" text-anchor="middle" font-family="'+escx(FONT)+'" font-size="12" font-weight="600" fill="#bae6fd">'+escx(l)+'</text>';});}
    if(n.depth>0&&n.children&&n.children.length&&!forExport){
      var cx=n.x+n.side*(n.w/2+11),col2=c,isC=!!self.collapsed[n.id];
      g+='<g class="mm-toggle" data-toggle="'+n.id+'"><circle cx="'+cx.toFixed(1)+'" cy="'+n.y.toFixed(1)+'" r="18" fill="transparent"/><circle cx="'+cx.toFixed(1)+'" cy="'+n.y.toFixed(1)+'" r="'+(isC?10:8)+'" fill="'+C.surface+'" stroke="'+col2+'" stroke-width="1.6"/>';
      g+='<text x="'+cx.toFixed(1)+'" y="'+(n.y+4).toFixed(1)+'" text-anchor="middle" font-family="'+escx(FONT)+'" font-size="'+(isC?10.5:13)+'" font-weight="800" fill="'+col2+'">'+(isC?n.children.length:'−')+'</text></g>';
    }
    g+='</g>';nodes.push(g);
  });
  return edges.join('')+nodes.join('');
};
MindMap.prototype.isVisible=function(n){var p=n.parent;while(p){if(this.collapsed[p.id])return false;p=p.parent;}return true;};
MindMap.prototype.apply=function(){this.vp.setAttribute('transform','translate('+this.t.x.toFixed(1)+' '+this.t.y.toFixed(1)+') scale('+this.t.k.toFixed(4)+')');};
MindMap.prototype.render=function(){this.layout();this.vp.innerHTML=this.draw(false);this.apply();};
/* 依畫布長寬比，自動選擇「左右平衡」或「全部向右」版面，取可讀性較高者 */
MindMap.prototype.chooseMode=function(){
  var W=this.svg.clientWidth,H=this.svg.clientHeight;if(!W||!H){this.mode=this.mode||'balanced';return;}
  var best=null,self=this;
  ['balanced','right'].forEach(function(m){self.mode=m;self.layout();var b=self.bbox(),k=Math.min((W-24)/(b.x2-b.x1),(H-24)/(b.y2-b.y1));
    if(!best||k>best.k*1.08)best={m:m,k:k};});
  this.mode=best.m;this.bestK=best.k;
};
MindMap.prototype.autoReadable=function(){
  var W=this.svg.clientWidth,H=this.svg.clientHeight;if(!W||!H)return false;
  var self=this,maxD=0;Object.keys(this.idx).forEach(function(k){maxD=Math.max(maxD,self.idx[k].depth);});
  this.collapsed={};
  for(var d=maxD-1;d>=1;d--){
    this.chooseMode();if(this.bestK>=0.72)break;
    Object.keys(this.idx).forEach(function(k){var n=self.idx[k];if(n.depth===d&&n.children&&n.children.length)self.collapsed[k]=true;});
  }
  return true;
};
MindMap.prototype.relayout=function(){if(!this.autoDone&&this.autoReadable())this.autoDone=true;this.chooseMode();this.render();this.fit();};
MindMap.prototype.bbox=function(){
  var self=this,b={x1:Infinity,y1:Infinity,x2:-Infinity,y2:-Infinity};
  Object.keys(this.idx).forEach(function(k){var n=self.idx[k];if(n.x===undefined||!self.isVisible(n))return;
    b.x1=Math.min(b.x1,n.x-n.w/2-24);b.x2=Math.max(b.x2,n.x+n.w/2+24);b.y1=Math.min(b.y1,n.y-n.h/2-12);b.y2=Math.max(b.y2,n.y+n.h/2+12);});
  return b;
};
MindMap.prototype.fit=function(){
  var W=this.svg.clientWidth,H=this.svg.clientHeight;if(!W||!H)return;
  var b=this.bbox(),bw=b.x2-b.x1,bh=b.y2-b.y1;
  var k=Math.max(0.28,Math.min(1.2,Math.min((W-24)/bw,(H-24)/bh)));
  this.t={k:k,x:W/2-(b.x1+bw/2)*k,y:H/2-(b.y1+bh/2)*k};this.apply();
};
MindMap.prototype.zoomAt=function(f,cx,cy){
  var k=Math.max(0.2,Math.min(3,this.t.k*f));f=k/this.t.k;
  this.t.x=cx-(cx-this.t.x)*f;this.t.y=cy-(cy-this.t.y)*f;this.t.k=k;this.apply();
};
MindMap.prototype.toggle=function(id){
  var n=this.idx[id];if(!n||!n.children||!n.children.length)return;
  var sx=this.t.x+n.x*this.t.k,sy=this.t.y+n.y*this.t.k;
  this.collapsed[id]=!this.collapsed[id];this.render();
  this.t.x=sx-n.x*this.t.k;this.t.y=sy-n.y*this.t.k;this.apply();
  var el=this.vp.querySelector('[data-id="'+id+'"]');if(el)el.focus({preventScroll:true});
};
MindMap.prototype.go=function(n){
  var el=document.querySelector(n.target);if(!el)return;
  el.scrollIntoView({behavior:'smooth',block:'start'});
  el.animate&&el.animate([{boxShadow:'0 0 0 0 rgba(56,189,248,0)'},{boxShadow:'0 0 0 6px rgba(56,189,248,.45)'},{boxShadow:'0 0 0 0 rgba(56,189,248,0)'}],{duration:1400,delay:350});
};
MindMap.prototype.activate=function(id,fromToggle){
  var n=this.idx[id];if(!n)return;
  var kids=n.children&&n.children.length;
  if(fromToggle||(kids&&this.collapsed[id])){this.toggle(id);return;}  /* 收合中：先展開，再點一次才跳轉 */
  if(n.target){this.go(n);return;}
  if(kids)this.toggle(id);
};
MindMap.prototype.bind=function(){
  var self=this,svg=this.svg,ptrs={},drag=null,pinch=null,moved=false;
  svg.addEventListener('pointerdown',function(e){
    ptrs[e.pointerId]={x:e.clientX,y:e.clientY};moved=false;
    var ids=Object.keys(ptrs);
    if(ids.length===2){var a=ptrs[ids[0]],b=ptrs[ids[1]];pinch={d:Math.hypot(a.x-b.x,a.y-b.y)};drag=null;}
    else{drag={x:e.clientX,y:e.clientY,tx:self.t.x,ty:self.t.y};}
    try{svg.setPointerCapture(e.pointerId);}catch(_){}
  });
  svg.addEventListener('pointermove',function(e){
    if(!ptrs[e.pointerId])return;ptrs[e.pointerId]={x:e.clientX,y:e.clientY};
    var ids=Object.keys(ptrs);
    if(pinch&&ids.length===2){var a=ptrs[ids[0]],b=ptrs[ids[1]],d=Math.hypot(a.x-b.x,a.y-b.y),r=svg.getBoundingClientRect();
      self.zoomAt(d/pinch.d,(a.x+b.x)/2-r.left,(a.y+b.y)/2-r.top);pinch.d=d;moved=true;return;}
    if(drag){var dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4){moved=true;svg.classList.add('dragging');}
      if(moved){self.t.x=drag.tx+dx;self.t.y=drag.ty+dy;self.apply();}}
  });
  function up(e){delete ptrs[e.pointerId];if(Object.keys(ptrs).length<2)pinch=null;if(!Object.keys(ptrs).length){drag=null;svg.classList.remove('dragging');}}
  svg.addEventListener('pointerup',up);svg.addEventListener('pointercancel',up);
  svg.addEventListener('click',function(e){
    if(moved){moved=false;return;}
    var tg=e.target.closest('[data-toggle]');if(tg){self.activate(tg.getAttribute('data-toggle'),true);return;}
    var nd=e.target.closest('.mm-node');if(nd)self.activate(nd.getAttribute('data-id'),false);
  });
  svg.addEventListener('keydown',function(e){
    var nd=e.target.closest&&e.target.closest('.mm-node');if(!nd)return;
    if(e.key==='Enter'||e.key===' '){e.preventDefault();self.activate(nd.getAttribute('data-id'),false);}
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();self.toggle(nd.getAttribute('data-id'));}
  });
  svg.addEventListener('wheel',function(e){
    if(!(e.ctrlKey||e.metaKey||document.fullscreenElement))return;
    e.preventDefault();var r=svg.getBoundingClientRect();self.zoomAt(Math.exp(-e.deltaY*0.0018),e.clientX-r.left,e.clientY-r.top);
  },{passive:false});
};
MindMap.prototype.expandAll=function(){this.collapsed={};this.relayout();};
MindMap.prototype.collapseAll=function(){var self=this;Object.keys(this.idx).forEach(function(k){var n=self.idx[k];if(n.depth>=1&&n.children&&n.children.length)self.collapsed[k]=true;});this.relayout();};
MindMap.prototype.exportSVG=function(){
  var b=this.bbox(),pad=24,w=Math.ceil(b.x2-b.x1+pad*2),h=Math.ceil(b.y2-b.y1+pad*2),bg=cssv('--solid')||'#fff';
  return '<svg xmlns="'+SVGNS+'" width="'+w+'" height="'+h+'" viewBox="'+(b.x1-pad).toFixed(1)+' '+(b.y1-pad).toFixed(1)+' '+w+' '+h+'"><rect x="'+(b.x1-pad)+'" y="'+(b.y1-pad)+'" width="'+w+'" height="'+h+'" fill="'+bg+'"/>'+this.draw(true)+'</svg>';
};
function download(name,blob){var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},800);}

var maps={},current='deck',card=document.getElementById('mmCard');
function getMap(name){
  if(!maps[name]){var host=card.querySelector('.mm-host[data-map="'+name+'"]');maps[name]=new MindMap(host,DATA.maps[name]);maps[name].relayout();}
  return maps[name];
}
function show(name){
  current=name;
  card.querySelectorAll('.mm-host').forEach(function(h){h.hidden=h.dataset.map!==name;});
  card.querySelectorAll('.seg-btn').forEach(function(b){var on=b.dataset.map===name;b.classList.toggle('active',on);b.setAttribute('aria-selected',String(on));});
  var m=getMap(name);requestAnimationFrame(function(){m.relayout();});
}
card.querySelectorAll('.seg-btn').forEach(function(b){b.addEventListener('click',function(){show(b.dataset.map);});});
card.querySelector('.mm-tools').addEventListener('click',function(e){
  var btn=e.target.closest('[data-act]');if(!btn)return;var m=getMap(current),svg=m.svg,act=btn.dataset.act;
  if(act==='fit')m.fit();
  else if(act==='zoomin')m.zoomAt(1.2,svg.clientWidth/2,svg.clientHeight/2);
  else if(act==='zoomout')m.zoomAt(1/1.2,svg.clientWidth/2,svg.clientHeight/2);
  else if(act==='expand')m.expandAll();
  else if(act==='collapse')m.collapseAll();
  else if(act==='svg')download('mindmap-'+current+'.svg',new Blob([m.exportSVG()],{type:'image/svg+xml'}));
  else if(act==='png'){
    var src=m.exportSVG(),img=new Image(),url=URL.createObjectURL(new Blob([src],{type:'image/svg+xml'}));
    img.onload=function(){var c=document.createElement('canvas'),s=2;c.width=img.width*s;c.height=img.height*s;var x=c.getContext('2d');x.scale(s,s);x.drawImage(img,0,0);URL.revokeObjectURL(url);c.toBlob(function(bl){download('mindmap-'+current+'.png',bl);});};
    img.src=url;
  }
  else if(act==='full'){if(document.fullscreenElement)document.exitFullscreen();else if(card.requestFullscreen)card.requestFullscreen();}
});
document.addEventListener('fullscreenchange',function(){setTimeout(function(){getMap(current).relayout();},80);});
document.addEventListener('themechange',function(){Object.keys(maps).forEach(function(k){maps[k].render();});});
var resizeT,lastW=window.innerWidth;window.addEventListener('resize',function(){clearTimeout(resizeT);resizeT=setTimeout(function(){if(window.innerWidth!==lastW){lastW=window.innerWidth;getMap(current).relayout();}},150);});
show('deck');
})();
"""


# ===========================================================================
# 5. 命令列
# ===========================================================================
def _cli():
    import argparse
    ap = argparse.ArgumentParser(description="PPTX → 心智圖 × 深入淺出 Java 教學頁")
    ap.add_argument("pptx")
    ap.add_argument("--day", type=int, default=None)
    ap.add_argument("--title", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--dump", action="store_true", help="只輸出解析結果 JSON（除錯用）")
    a = ap.parse_args()
    data = open(a.pptx, "rb").read()
    deck = parse_pptx(data)
    if a.dump:
        d = dict(deck)
        d["media"] = {k: len(v) for k, v in deck["media"].items()}
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    title = a.title or suggest_title(deck, a.day)
    out = a.out or os.path.splitext(a.pptx)[0] + "_tutorial.html"
    base = os.path.splitext(os.path.basename(out))[0] + "_media"
    page, meta, media = build_page(deck, title=title, source_filename=os.path.basename(a.pptx), day=a.day, media_base=base)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    if media:
        mdir = os.path.join(os.path.dirname(os.path.abspath(out)), base)
        os.makedirs(mdir, exist_ok=True)
        for name, blob in media:
            with open(os.path.join(mdir, name), "wb") as f:
                f.write(blob)
    print(json.dumps({"out": out, **{k: meta[k] for k in ("numSlides", "concepts", "quizCount", "mindmapNodes")}}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _cli()
