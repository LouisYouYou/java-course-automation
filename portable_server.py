#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JAVA共學趣｜Portable 本機自動化同步比對 & PDF Java 逐行詳解教學中心伺服器
- 零外部相依（內建攜帶式 Python 3.10 + pypdf）
- 支援教室伺服器差異掃描、Diff 比對、一鍵同步、PDF 逐行詳解教學頁生成、與安全部署至 Vercel（自動保留 api/* 並排除本機專用檔）
"""

import base64
import concurrent.futures
import datetime
import difflib
import hashlib
import html
import http.client
import http.server
import json
import mimetypes
import os
import re
import signal
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(BASE_DIR, "runtime", "vendor")
if os.path.isdir(VENDOR_DIR) and VENDOR_DIR not in sys.path:
    sys.path.insert(0, VENDOR_DIR)

ENV_LOCAL_PATH = os.path.join(BASE_DIR, ".env.local")


def load_env_local():
    env = {}
    if os.path.isfile(ENV_LOCAL_PATH):
        try:
            with open(ENV_LOCAL_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
        except Exception:
            pass
    return env


def get_config(key: str, default: str = "") -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    return load_env_local().get(key, "").strip() or default


def _resolve_portal_dir() -> str:
    cfg = get_config("PORTAL_DIR", "")
    if cfg:
        return os.path.abspath(cfg if os.path.isabs(cfg) else os.path.join(BASE_DIR, cfg))
    candidates = [
        os.path.join(BASE_DIR, "portal"),
        os.path.join(BASE_DIR, "..", "java-course-portal"),
        os.path.join(BASE_DIR, "..", "..", "01-web-and-apps", "java-course-portal"),
    ]
    for cand in candidates:
        full = os.path.abspath(cand)
        if os.path.isfile(os.path.join(full, "index.html")):
            return full
    return os.path.abspath(os.path.join(BASE_DIR, "portal"))


PORTAL_DIR = _resolve_portal_dir()
AUTOMATION_STUDIO_JS_PATH = os.path.join(BASE_DIR, "automation_studio.js")
GENERATED_DIR = os.path.join(PORTAL_DIR, "generated")
UPLOADS_DIR = os.path.join(GENERATED_DIR, "uploads")
GEN_INDEX_PATH = os.path.join(GENERATED_DIR, "index.json")
DEPLOY_HISTORY_PATH = os.path.join(GENERATED_DIR, "deploy-history.json")
COURSE_DATA_PATH = os.path.join(PORTAL_DIR, "assets", "course-data.js")

VERCEL_TEAM_ID = get_config("VERCEL_TEAM_ID", "")
VERCEL_PROJECT_ID = get_config("VERCEL_PROJECT_ID", "")
VERCEL_PROJECT_NAME = get_config("VERCEL_PROJECT_NAME", "java-course-portal")
VERCEL_PROD_URL = get_config("VERCEL_PROD_URL", "")
CLASSROOM_SOURCE_URL = get_config("CLASSROOM_SOURCE_URL", "http://127.0.0.1:5500/")

TEXT_EXTS = {".txt", ".java", ".html", ".htm", ".css", ".js", ".json", ".md", ".svg", ".xml"}
LARGE_FILE_LIMIT = 25 * 1024 * 1024  # 25 MB
DEPLOY_EXCLUDE_FILES = {
    "AGENTS.md",
    "README.md",
    ".gitignore",
    ".DS_Store",
    "Thumbs.db",
    "Desktop.ini",
    "package.json",
    "package-lock.json",
    "server.mjs",
    "start-local.bat",
    "assets/automation-studio.js",
    "generated/deploy-history.json",
}
DEPLOY_EXCLUDE_DIRS = {
    "node_modules",
    ".git",
    ".vercel",
    ".agents",
    ".vscode",
    "__pycache__",
    "automation",
    "scripts",
    "runtime",
}
DEPLOY_EXCLUDE_EXTS = {".exe", ".dmg", ".msi", ".log", ".zip"}

os.makedirs(GENERATED_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)


def get_vercel_token():
    return get_config("VERCEL_TOKEN", "")


def sha1_bytes(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def safe_join_portal(rel_path: str) -> str:
    norm = rel_path.replace("\\", "/").lstrip("/")
    full = os.path.abspath(os.path.join(PORTAL_DIR, *norm.split("/")))
    if not full.startswith(os.path.abspath(PORTAL_DIR)):
        raise ValueError("Invalid path outside portal directory")
    return full


def read_json_file(path, default):
    if not os.path.isfile(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def write_json_file(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load_course_data():
    with open(COURSE_DATA_PATH, "r", encoding="utf-8") as f:
        raw = f.read()
    m = re.search(r"(.*?window\.COURSE_DATA\s*=\s*)(\{.*\})(\s*;?\s*)$", raw, re.S)
    if not m:
        raise RuntimeError("無法解析 assets/course-data.js")
    return m.group(1), json.loads(m.group(2)), m.group(3)


def save_course_data(prefix, data, suffix):
    data["generatedAt"] = datetime.datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    days = data.get("days", [])
    days.sort(key=lambda d: int(d.get("number", 999)))
    ex_cnt = sum(len(d.get("examples", [])) for d in days)
    lbl_cnt = sum(1 for d in days for ex in d.get("examples", []) if ex.get("lineByLine"))
    res_cnt = sum(len(d.get("resources", [])) for d in days)
    data["stats"] = {
        "dayCount": len(days),
        "exampleCount": ex_cnt,
        "lineTutorialCount": lbl_cnt,
        "resourceCount": res_cnt,
        "missingLinks": 0,
    }
    with open(COURSE_DATA_PATH, "w", encoding="utf-8") as f:
        f.write(prefix + json.dumps(data, ensure_ascii=False, indent=2) + suffix)


# ---------------------------------------------------------------------------
# Java Line-by-Line Analyzer & Lab 25 Visual Beginner Guide PDF Generator
# (直接由 pdf_visual_guide.py 驅動：智慧生成頁面模式 ＋ 完全步驟 ＋ 新手完全圖解版)
# ---------------------------------------------------------------------------
def _load_pdf_visual_engine():
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    try:
        import pdf_visual_guide as pvg
        return pvg
    except Exception as e:
        raise RuntimeError(f"無法載入 pdf_visual_guide.py 模組：{e}") from e


def analyze_java_line(line: str, line_no: int):
    return _load_pdf_visual_engine().analyze_java_line(line, line_no)


def detect_concepts(code: str):
    return _load_pdf_visual_engine().detect_concepts(code)


def extract_code_blocks_from_text(pages_text):
    return _load_pdf_visual_engine().extract_code_blocks_from_text(pages_text)


def render_tutorial_html(title, source_name, num_pages, sections, concepts, target_day_num: int = 10, full_text: str = ""):
    pvg = _load_pdf_visual_engine()
    html_doc, _ = pvg.render_visual_beginner_guide_html(
        title=title,
        source_name=source_name,
        num_pages=num_pages,
        sections=sections,
        concepts=concepts,
        target_day_num=target_day_num,
        full_text=full_text,
    )
    return html_doc


def parse_pdf_bytes_and_generate(pdf_bytes: bytes, source_filename: str, title: str = "", target_day_num: int = 10, add_to_course: bool = True):
    pvg = _load_pdf_visual_engine()
    res = pvg.generate_pdf_visual_guide(
        pdf_bytes=pdf_bytes,
        source_filename=source_filename,
        title=title,
        target_day_num=target_day_num,
    )

    clean_title = res["title"]
    html_content = res["html"]
    num_pages = res["numPages"]
    sections = res["sections"]
    concepts = res["concepts"]
    code_count = res["codeCount"]
    total_explained = res["totalExplained"]
    meta = res["meta"]

    slug = re.sub(r'[\\/:*?"<>|\s]+', "_", clean_title).strip("_") or f"pdf_{int(time.time())}"

    upload_path = os.path.join(UPLOADS_DIR, os.path.basename(source_filename))
    with open(upload_path, "wb") as f:
        f.write(pdf_bytes)

    out_name = f"{slug}_tutorial.html"
    out_path = os.path.join(GENERATED_DIR, out_name)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    rel_path = f"generated/{out_name}"
    url_path = "/generated/" + urllib.parse.quote(out_name)
    record = {
        "slug": slug,
        "kind": "pdf-visual-guide",
        "generatorMode": meta.get("generatorMode", "visual_beginner_guide"),
        "docMode": meta.get("docMode", "oop_lab"),
        "docModeBadge": meta.get("docModeBadge", "完全步驟＋新手完全圖解版"),
        "title": clean_title,
        "sourceFileName": os.path.basename(source_filename),
        "sourcePdfRelPath": f"generated/uploads/{os.path.basename(source_filename)}",
        "relPath": rel_path,
        "url": url_path,
        "numPages": num_pages,
        "sectionCount": len(sections),
        "stepCount": meta.get("stepCount", 0),
        "svgCount": meta.get("svgCount", 0),
        "quizCount": meta.get("quizCount", 0),
        "codeBlockCount": code_count,
        "totalExplainedLines": total_explained,
        "concepts": concepts,
        "sizeBytes": len(html_content.encode("utf-8")),
        "createdAt": datetime.datetime.utcnow().isoformat() + "Z",
        "targetDayNum": target_day_num,
    }

    gen_list = read_json_file(GEN_INDEX_PATH, [])
    gen_list = [g for g in gen_list if g.get("slug") != slug]
    gen_list.insert(0, record)
    write_json_file(GEN_INDEX_PATH, gen_list)

    course_reg = None
    if add_to_course:
        prefix, data, suffix = load_course_data()
        day_id = f"day{target_day_num}"
        day = next((d for d in data["days"] if d["id"] == day_id), None)
        if day is None:
            day = {
                "id": day_id,
                "number": target_day_num,
                "title": f"Day {target_day_num}｜{clean_title}",
                "shortTitle": clean_title[:16],
                "summary": f"透過自動化中心新增 Day {target_day_num} 完全步驟＋新手完全圖解版教材。",
                "objectives": [f"研讀並演練 {clean_title}"],
                "notes": [],
                "hasExamHtml": False,
                "examFileName": "",
                "examLinks": [],
                "examples": [],
                "resources": [],
            }
            data["days"].append(day)
        res_list = day.setdefault("resources", [])
        res_list[:] = [r for r in res_list if r.get("relPath") != rel_path]
        res_list.insert(0, {
            "fileName": out_name,
            "relPath": rel_path,
            "kind": "html",
            "ext": "html",
            "sizeBytes": record["sizeBytes"],
            "label": f"🗺️ {clean_title}（完全步驟＋新手完全圖解版）",
            "desc": (
                f"由 {record['sourceFileName']} 智慧生成（{meta.get('stepCount', 0)} 步圖解、"
                f"{meta.get('svgCount', 0)} 張 SVG、{code_count} 段程式、{total_explained} 行詳解與即時記憶體模擬器）"
            ),
        })
        save_course_data(prefix, data, suffix)
        course_reg = {"dayId": day_id, "relPath": rel_path}

    return {
        "ok": True,
        "record": record,
        "courseRegistration": course_reg,
        "meta": meta,
        "preview": {"sections": [{"heading": s["heading"], "pageStart": s["pageStart"], "codeBlocks": [{"title": b["title"], "lineCount": b["lineCount"], "concepts": b["concepts"]} for b in s["codeBlocks"]]} for s in sections]},
    }


# ---------------------------------------------------------------------------
# PPTX → 心智圖 × 深入淺出 Java 教學頁（pptx_tutorial.py + java_teaching_kb.py）
# ---------------------------------------------------------------------------
COMPANION_EXTS = (".txt", ".java")
COMPANION_MAX_FILES = 12
COMPANION_MAX_BYTES = 30 * 1024


def _load_pptx_engine():
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    try:
        import pptx_tutorial  # noqa: WPS433
    except Exception as e:
        raise RuntimeError(f"無法載入 PPTX 教學產生器（pptx_tutorial.py / java_teaching_kb.py）：{e}") from e
    return pptx_tutorial


def latest_day_num(default=1):
    nums = []
    for entry in os.listdir(PORTAL_DIR):
        m = re.match(r"^day(\d+)$", entry, re.I)
        if m and os.path.isdir(os.path.join(PORTAL_DIR, entry)):
            nums.append(int(m.group(1)))
    try:
        _, data, _ = load_course_data()
        nums += [int(d.get("number", 0)) for d in data.get("days", [])]
    except Exception:
        pass
    return max(nums) if nums else default


def day_num_from_path(path):
    m = re.search(r"(?:^|[\\/])day(\d+)[\\/]", path.replace("\\", "/") if path else "", re.I)
    return int(m.group(1)) if m else None


def collect_companion_files(folder):
    """同資料夾內的 .txt / .java 範例程式，作為教學頁的「實作對照」。"""
    out = []
    if not folder or not os.path.isdir(folder):
        return out
    for fn in sorted(os.listdir(folder), key=str.lower):
        full = os.path.join(folder, fn)
        if not os.path.isfile(full) or not fn.lower().endswith(COMPANION_EXTS):
            continue
        if os.path.getsize(full) > COMPANION_MAX_BYTES:
            continue
        code = open(full, "r", encoding="utf-8", errors="replace").read().lstrip("\ufeff")
        if not re.search(r"\b(class|interface|record|enum)\s+\w+", code):
            continue  # 只收 Java 程式，略過一般文字檔
        out.append({"fileName": fn, "code": code})
        if len(out) >= COMPANION_MAX_FILES:
            break
    return out


def _register_resource(day_num, rel_path, out_name, size_bytes, label, desc, day_title="", day_summary="", objectives=None):
    prefix, data, suffix = load_course_data()
    day_id = f"day{day_num}"
    day = next((d for d in data["days"] if d["id"] == day_id), None)
    if day is None:
        day = {
            "id": day_id,
            "number": day_num,
            "title": day_title or f"Day {day_num}｜Java SE 21 實作課程",
            "shortTitle": (day_title.split("｜", 1)[-1] if day_title else f"Day {day_num}")[:16],
            "summary": day_summary or f"透過自動化中心新增 Day {day_num} 單元教材。",
            "objectives": objectives or [],
            "notes": [],
            "hasExamHtml": False,
            "examFileName": "",
            "examLinks": [],
            "examples": [],
            "resources": [],
        }
        data["days"].append(day)
    res_list = day.setdefault("resources", [])
    res_list[:] = [r for r in res_list if r.get("relPath") != rel_path]
    res_list.insert(0, {
        "fileName": out_name,
        "relPath": rel_path,
        "kind": "html",
        "ext": "html",
        "sizeBytes": size_bytes,
        "label": label,
        "desc": desc,
    })
    save_course_data(prefix, data, suffix)
    return {"dayId": day_id, "relPath": rel_path}


def parse_pptx_bytes_and_generate(pptx_bytes: bytes, source_filename: str, title: str = "", target_day_num=None,
                                  add_to_course: bool = True, companion_dir=None, companion_uploads=None):
    engine = _load_pptx_engine()
    try:
        deck = engine.parse_pptx(pptx_bytes)
    except Exception as e:
        raise RuntimeError(f"PPTX 解析失敗（請確認是 PowerPoint 2007+ 的 .pptx 檔）：{e}") from e
    day_num = int(target_day_num) if target_day_num else latest_day_num()
    clean_title = title.strip() or engine.suggest_title(deck, day_num)
    slug = re.sub(r'[\\/:*?"<>|\s]+', "_", clean_title).strip("_") or f"pptx_{int(time.time())}"
    base_name = os.path.basename(source_filename)

    upload_path = os.path.join(UPLOADS_DIR, base_name)
    with open(upload_path, "wb") as f:
        f.write(pptx_bytes)

    # 實作對照程式來源優先序：一併上傳的 .java/.txt → 簡報所在資料夾 → 上次產生同一頁時保存的副本
    code_rel = f"generated/uploads/{slug}_code"
    code_dir = os.path.join(UPLOADS_DIR, f"{slug}_code")
    companions = []
    for up in companion_uploads or []:
        fn = os.path.basename(str(up.get("fileName", "")))
        code = str(up.get("code", "")).lstrip("\ufeff")
        if (fn.lower().endswith(COMPANION_EXTS) and len(code.encode("utf-8")) <= COMPANION_MAX_BYTES
                and re.search(r"\b(class|interface|record|enum)\s+\w+", code)):
            companions.append({"fileName": fn, "code": code})
    companions = companions[:COMPANION_MAX_FILES] or collect_companion_files(companion_dir) or collect_companion_files(code_dir)
    if companions:  # 保存副本，之後重新上傳同一份簡報（未附程式）時仍可沿用
        os.makedirs(code_dir, exist_ok=True)
        keep = {c["fileName"] for c in companions}
        for fn in os.listdir(code_dir):
            if fn not in keep:
                os.remove(os.path.join(code_dir, fn))
        for c in companions:
            with open(os.path.join(code_dir, c["fileName"]), "w", encoding="utf-8", newline="") as f:
                f.write(c["code"])
    media_dir_name = f"{slug}_media"
    page, meta, media_files = engine.build_page(
        deck,
        title=clean_title,
        source_filename=base_name,
        source_url="uploads/" + urllib.parse.quote(base_name),
        day=day_num,
        companion_files=companions,
        analyze_line=analyze_java_line,
        media_base=urllib.parse.quote(media_dir_name),
        slug=slug,
    )

    media_dir = os.path.join(GENERATED_DIR, media_dir_name)
    if os.path.isdir(media_dir):
        for fn in os.listdir(media_dir):
            try:
                os.remove(os.path.join(media_dir, fn))
            except OSError:
                pass
    if media_files:
        os.makedirs(media_dir, exist_ok=True)
        for name, blob in media_files:
            with open(os.path.join(media_dir, name), "wb") as f:
                f.write(blob)
    elif os.path.isdir(media_dir):
        try:
            os.rmdir(media_dir)
        except OSError:
            pass

    out_name = f"{slug}_tutorial.html"
    with open(os.path.join(GENERATED_DIR, out_name), "w", encoding="utf-8") as f:
        f.write(page)

    rel_path = f"generated/{out_name}"
    size_bytes = len(page.encode("utf-8"))
    record = {
        "slug": slug,
        "kind": "pptx",
        "title": clean_title,
        "sourceFileName": base_name,
        "sourceRelPath": f"generated/uploads/{base_name}",
        "relPath": rel_path,
        "url": "/generated/" + urllib.parse.quote(out_name),
        "mediaDir": f"generated/{media_dir_name}" if media_files else "",
        "numPages": meta["numSlides"],
        "sectionCount": meta["contentSlides"],
        "codeBlockCount": meta["codeExampleCount"],
        "totalExplainedLines": meta["annotatedLines"],
        "quizCount": meta["quizCount"],
        "mindmapNodes": meta["mindmapNodes"],
        "bulletCount": meta["bulletCount"],
        "companionCount": len(companions),
        "companionDir": code_rel if companions else "",
        "concepts": meta["concepts"],
        "sizeBytes": size_bytes,
        "createdAt": datetime.datetime.utcnow().isoformat() + "Z",
        "targetDayNum": day_num,
    }
    gen_list = read_json_file(GEN_INDEX_PATH, [])
    gen_list = [g for g in gen_list if g.get("slug") != slug]
    gen_list.insert(0, record)
    write_json_file(GEN_INDEX_PATH, gen_list)

    course_reg = None
    if add_to_course:
        topics_txt = "、".join(meta["slideTitles"][:3]) or meta["deckTitle"]
        course_reg = _register_resource(
            day_num, rel_path, out_name, size_bytes,
            label=f"🧠 {clean_title}",
            desc=(f"由 {base_name} 自動產生：{meta['contentSlides']} 張投影片心智圖、{len(meta['concepts'])} 個觀念深入淺出解析、"
                  f"{meta['quizCount']} 題自我檢測"),
            day_title=f"Day {day_num}｜{topics_txt}",
            day_summary=f"{topics_txt}：以心智圖與深入淺出解析整理本單元簡報重點。",
            objectives=[f"理解 {c}" for c in meta["concepts"][:4]],
        )

    return {
        "ok": True,
        "record": record,
        "courseRegistration": course_reg,
        "preview": {
            "slides": meta["slideTitles"],
            "concepts": meta["concepts"],
            "coreTopicIds": meta["coreTopicIds"],
            "companions": [c["fileName"] for c in companions],
        },
    }


def list_local_pptx():
    out = []
    for root, dirs, fns in os.walk(PORTAL_DIR):
        dirs[:] = [d for d in dirs if d not in ("generated", "node_modules", ".git")]
        for fn in fns:
            if fn.lower().endswith(".pptx") and not fn.startswith("~$"):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, PORTAL_DIR).replace("\\", "/")
                out.append({"relPath": rel, "sizeBytes": os.path.getsize(full), "dayNum": day_num_from_path(rel)})
    out.sort(key=lambda x: (x["dayNum"] or 0, x["relPath"]))
    return out


def generate_pptx_from_local(rel_path, title="", target_day_num=None, add_to_course=True):
    p = safe_join_portal(rel_path)
    with open(p, "rb") as f:
        data = f.read()
    day = target_day_num or day_num_from_path(rel_path)
    return parse_pptx_bytes_and_generate(data, os.path.basename(p), title=title, target_day_num=day,
                                         add_to_course=add_to_course, companion_dir=os.path.dirname(p))


_SSL_CAFILE_CACHE = None


def _resolve_ssl_cafile():
    """尋找有效的系統根憑證束（修正 macOS Python.org 預設缺少 CA bundle 問題）。"""
    global _SSL_CAFILE_CACHE
    if _SSL_CAFILE_CACHE is not None:
        return _SSL_CAFILE_CACHE or None

    candidates = []
    env_ca = os.environ.get("SSL_CERT_FILE", "").strip()
    if env_ca:
        candidates.append(env_ca)

    default_ca = ssl.get_default_verify_paths().cafile
    if default_ca:
        candidates.append(default_ca)

    try:
        import certifi
        candidates.append(certifi.where())
    except Exception:
        pass

    candidates.extend([
        "/etc/ssl/cert.pem",
        "/opt/homebrew/etc/openssl@3/cert.pem",
        "/usr/local/etc/openssl@3/cert.pem",
        "/etc/ssl/certs/ca-certificates.crt",
        "/etc/pki/tls/certs/ca-bundle.crt",
    ])

    for cafile in candidates:
        if cafile and os.path.isfile(cafile):
            try:
                ssl.create_default_context(cafile=cafile)
                _SSL_CAFILE_CACHE = cafile
                return cafile
            except Exception:
                continue

    _SSL_CAFILE_CACHE = ""
    return None


def create_ssl_context():
    """建立獨立且已驗證的 SSLContext（多執行緒各自獨立使用，避免 OpenSSL 狀態競爭）。"""
    cafile = _resolve_ssl_cafile()
    if cafile:
        return ssl.create_default_context(cafile=cafile)
    return ssl.create_default_context()


def get_ssl_context():
    return create_ssl_context()


class _VercelKeepAliveClient:
    """使用 HTTP/1.1 Keep-Alive 長連線與自動指數退避重試呼叫 Vercel REST API，
    避免數百檔案同時建立冷 TLS 握手造成 handshake timeout。"""

    def __init__(self, token: str, host: str = "api.vercel.com"):
        self.token = token
        self.host = host
        self._local = threading.local()
        self._conns = []
        self._lock = threading.Lock()

    def _get_conn(self, timeout: int):
        conn = getattr(self._local, "conn", None)
        if conn is None:
            ctx = create_ssl_context()
            conn = http.client.HTTPSConnection(self.host, 443, timeout=timeout, context=ctx)
            self._local.conn = conn
            with self._lock:
                self._conns.append(conn)
        else:
            conn.timeout = timeout
            if conn.sock is not None:
                try:
                    conn.sock.settimeout(timeout)
                except Exception:
                    pass
        return conn

    def _reset_conn(self):
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
            self._local.conn = None

    def close_all(self):
        with self._lock:
            for c in self._conns:
                try:
                    c.close()
                except Exception:
                    pass
            self._conns.clear()

    def request(self, method: str, path: str, body: bytes = None, headers: dict = None, timeout: int = 60, retries: int = 4):
        req_headers = {
            "Authorization": f"Bearer {self.token}",
            "Connection": "keep-alive",
            "User-Agent": "JavaCoursePortal-Portable/1.1",
        }
        if headers:
            req_headers.update(headers)
        if body is not None and "Content-Length" not in req_headers:
            req_headers["Content-Length"] = str(len(body))

        last_err = None
        for attempt in range(retries):
            try:
                conn = self._get_conn(timeout)
                conn.request(method, path, body=body, headers=req_headers)
                resp = conn.getresponse()
                raw = resp.read()
                status = resp.status
                # Retry on rate limit or transient 5xx
                if status in (429, 500, 502, 503, 504) and attempt < retries - 1:
                    self._reset_conn()
                    time.sleep(min(8.0, 0.8 * (2 ** attempt)))
                    continue
                return status, raw
            except (TimeoutError, socket.timeout, ssl.SSLError, http.client.HTTPException, ConnectionError, OSError) as e:
                last_err = e
                self._reset_conn()
                if attempt < retries - 1:
                    time.sleep(min(8.0, 0.8 * (2 ** attempt)))
                    continue
                raise RuntimeError(f"Vercel 連線逾時或中斷（重試 {retries} 次仍失敗）：{e}") from e
        raise RuntimeError(f"Vercel API 請求失敗：{last_err}")


# ---------------------------------------------------------------------------
# Remote Classroom Scanner, Diff & Local Sync
# ---------------------------------------------------------------------------
def http_fetch_bytes(url: str, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "JavaCoursePortal-Portable/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=get_ssl_context()) as resp:
        return resp.read(), resp.headers


def extract_links_from_html(html_text: str):
    return re.findall(r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html_text, re.I | re.S)


def scan_remote_source(source_url: str):
    base = source_url.strip().rstrip("/") + "/"
    root_bytes, _ = http_fetch_bytes(base, timeout=12)
    root_html = root_bytes.decode("utf-8", errors="replace")

    day_links = []
    for href, inner in extract_links_from_html(root_html):
        m = re.search(r"(day(\d+))(?:/([^?#]*))?", href, re.I)
        if m:
            day_id = m.group(1).lower()
            day_num = int(m.group(2))
            full_url = urllib.parse.urljoin(base, href)
            if not any(x["dayId"] == day_id for x in day_links):
                day_links.append({"dayId": day_id, "dayNum": day_num, "url": full_url})
    day_links.sort(key=lambda x: x["dayNum"])

    items = []
    seen_rel = set()

    for dl in day_links:
        day_id = dl["dayId"]
        day_num = dl["dayNum"]
        try:
            page_bytes, _ = http_fetch_bytes(dl["url"], timeout=12)
            page_html = page_bytes.decode("utf-8", errors="replace")
        except Exception as e:
            items.append({
                "dayId": day_id, "dayNum": day_num, "fileName": "index", "relPath": f"{day_id}/exam.html",
                "label": f"{day_id} 索引頁", "ext": ".html", "status": "error", "note": str(e),
                "localExists": False, "localSize": None, "remoteSize": None, "selectable": False, "canDiff": False,
            })
            continue

        for href, raw_label in extract_links_from_html(page_html):
            if href.startswith(("#", "javascript:", "mailto:", "http://", "https://")) and not href.startswith(base):
                continue
            if href.startswith("..") or href in ("/", "./"):
                continue
            file_url = urllib.parse.urljoin(dl["url"], href)
            parsed = urllib.parse.urlparse(file_url)
            rel_path = urllib.parse.unquote(parsed.path).lstrip("/")
            if not rel_path or rel_path.endswith("/") or rel_path in seen_rel:
                continue
            seen_rel.add(rel_path)
            fname = os.path.basename(rel_path)
            ext = os.path.splitext(fname)[1].lower()
            label = re.sub(r"<[^>]+>", "", raw_label).strip() or fname

            local_path = os.path.join(PORTAL_DIR, *rel_path.split("/"))
            local_exists = os.path.isfile(local_path)
            local_bytes = open(local_path, "rb").read() if local_exists else None
            local_size = len(local_bytes) if local_bytes is not None else None

            if ext in DEPLOY_EXCLUDE_EXTS:
                items.append({
                    "dayId": day_id, "dayNum": day_num, "fileName": fname, "relPath": rel_path,
                    "label": label, "ext": ext, "status": "skipped_large", "note": "大型安裝檔略過",
                    "localExists": local_exists, "localSize": local_size, "remoteSize": None,
                    "selectable": False, "canDiff": False,
                })
                continue

            try:
                rbytes, _ = http_fetch_bytes(file_url, timeout=15)
                rsize = len(rbytes)
                if rsize > LARGE_FILE_LIMIT:
                    status, note, sel = "skipped_large", "超過 25MB 略過", False
                elif not local_exists:
                    status, note, sel = "new", "教室新增檔案", True
                elif sha1_bytes(local_bytes) == sha1_bytes(rbytes):
                    status, note, sel = "same", "內容一致", False
                else:
                    status, note, sel = "modified", "遠端內容已更新", True
                items.append({
                    "dayId": day_id, "dayNum": day_num, "fileName": fname, "relPath": rel_path,
                    "label": label, "ext": ext, "status": status, "note": note,
                    "localExists": local_exists, "localSize": local_size, "remoteSize": rsize,
                    "selectable": sel, "canDiff": (status == "modified" and ext in TEXT_EXTS),
                })
            except urllib.error.HTTPError as e:
                items.append({
                    "dayId": day_id, "dayNum": day_num, "fileName": fname, "relPath": rel_path,
                    "label": label, "ext": ext, "status": "missing_remote", "note": f"HTTP {e.code}",
                    "localExists": local_exists, "localSize": local_size, "remoteSize": None,
                    "selectable": False, "canDiff": False,
                })
            except Exception as e:
                items.append({
                    "dayId": day_id, "dayNum": day_num, "fileName": fname, "relPath": rel_path,
                    "label": label, "ext": ext, "status": "error", "note": str(e),
                    "localExists": local_exists, "localSize": local_size, "remoteSize": None,
                    "selectable": False, "canDiff": False,
                })

    # Add local-only files under day*
    for entry in sorted(os.listdir(PORTAL_DIR)):
        m = re.match(r"^day(\d+)$", entry, re.I)
        if not m:
            continue
        day_dir = os.path.join(PORTAL_DIR, entry)
        if not os.path.isdir(day_dir):
            continue
        for fn in sorted(os.listdir(day_dir)):
            rel = f"{entry}/{fn}"
            if rel in seen_rel:
                continue
            full = os.path.join(day_dir, fn)
            if os.path.isfile(full):
                items.append({
                    "dayId": entry.lower(), "dayNum": int(m.group(1)), "fileName": fn, "relPath": rel,
                    "label": fn, "ext": os.path.splitext(fn)[1].lower(), "status": "local_only",
                    "note": "僅存在本機", "localExists": True, "localSize": os.path.getsize(full),
                    "remoteSize": None, "selectable": False, "canDiff": False,
                })

    summary = {
        "total": len(items),
        "newCount": sum(1 for x in items if x["status"] == "new"),
        "modifiedCount": sum(1 for x in items if x["status"] == "modified"),
        "sameCount": sum(1 for x in items if x["status"] == "same"),
        "localOnlyCount": sum(1 for x in items if x["status"] == "local_only"),
        "missingRemoteCount": sum(1 for x in items if x["status"] == "missing_remote"),
    }
    return {"ok": True, "source": base, "dayPages": day_links, "items": items, "summary": summary}


def sync_local_course_data():
    prefix, data, suffix = load_course_data()
    added_days = 0
    updated_examples = 0
    added_resources = 0
    fixed_note_days = 0

    day_dirs = []
    for entry in os.listdir(PORTAL_DIR):
        m = re.match(r"^day(\d+)$", entry, re.I)
        if m and os.path.isdir(os.path.join(PORTAL_DIR, entry)):
            day_dirs.append((int(m.group(1)), entry.lower()))
    day_dirs.sort()

    for num, day_id in day_dirs:
        day = next((d for d in data["days"] if d["id"] == day_id), None)
        if day is None:
            day = {
                "id": day_id,
                "number": num,
                "title": f"Day {num}｜Java SE 21 實作課程",
                "shortTitle": f"Day {num} 實作單元",
                "summary": f"本機同步建立之 Day {num} 課程單元。",
                "objectives": [f"完成 Day {num} 課堂實作範例"],
                "notes": [],
                "hasExamHtml": False,
                "examFileName": "",
                "examLinks": [],
                "examples": [],
                "resources": [],
            }
            data["days"].append(day)
            added_days += 1

        day_path = os.path.join(PORTAL_DIR, day_id)
        for fn in sorted(os.listdir(day_path)):
            full = os.path.join(day_path, fn)
            if not os.path.isfile(full):
                continue
            ext = os.path.splitext(fn)[1].lower()
            rel = f"{day_id}/{fn}"
            if ext in (".txt", ".java"):
                code = open(full, "r", encoding="utf-8", errors="replace").read()
                existing = next((e for e in day["examples"] if e["fileName"] == fn), None)
                if existing:
                    if existing.get("code") != code:
                        existing["code"] = code
                        existing["lineCount"] = len(code.splitlines())
                        existing["sizeBytes"] = len(code.encode("utf-8"))
                        existing["lineByLine"] = [x for x in (analyze_java_line(l, i + 1) for i, l in enumerate(code.splitlines())) if x]
                        updated_examples += 1
                else:
                    cname_m = re.search(r"class\s+(\w+)", code)
                    cname = cname_m.group(1) if cname_m else os.path.splitext(fn)[0]
                    ex_id = f"{day_id}-{re.sub(r'[^A-Za-z0-9]+', '_', fn)}"
                    lbl = [x for x in (analyze_java_line(l, i + 1) for i, l in enumerate(code.splitlines())) if x]
                    day["examples"].append({
                        "id": ex_id,
                        "fileName": fn,
                        "relPath": rel,
                        "className": cname,
                        "badge": os.path.splitext(fn)[0],
                        "title": f"{os.path.splitext(fn)[0]}｜{cname} 實作範例",
                        "concepts": detect_concepts(code),
                        "explanation": f"本機同步收錄之 {rel} 實作範例（共 {len(code.splitlines())} 行）。",
                        "details": [],
                        "beginnerTip": "點程式碼任一行可查看白話逐行解說，也可一鍵帶到寫碼沙盒改寫試跑！",
                        "code": code,
                        "lineCount": len(code.splitlines()),
                        "sizeBytes": len(code.encode("utf-8")),
                        "lineByLine": lbl,
                    })
                    updated_examples += 1
            elif ext in (".pdf", ".html", ".pptx", ".mp4", ".docx") and fn.lower() != "exam.html":
                if not any(r.get("relPath") == rel for r in day.get("resources", [])):
                    kind = "pdf" if ext == ".pdf" else "html" if ext == ".html" else "slides" if ext == ".pptx" else "video" if ext == ".mp4" else "doc"
                    day.setdefault("resources", []).append({
                        "fileName": fn,
                        "relPath": rel,
                        "kind": kind,
                        "ext": ext.lstrip("."),
                        "sizeBytes": os.path.getsize(full),
                        "label": f"Day {num}｜{fn}",
                        "desc": f"Day {num} 課堂教材檔案",
                    })
                    added_resources += 1

    save_course_data(prefix, data, suffix)
    return {
        "ok": True,
        "dayCount": len(data["days"]),
        "addedDays": added_days,
        "updatedExamples": updated_examples,
        "addedResources": added_resources,
        "fixedNoteDays": fixed_note_days,
    }


# ---------------------------------------------------------------------------
# Pure-Python Safe Vercel Deployment (always keeps api/*, excludes local-only)
# ---------------------------------------------------------------------------
def run_vercel_deploy(mode="preview", reason="Portable 手動部署", generated_page_url=None):
    t0 = time.time()
    token = get_vercel_token()
    team_id = get_config("VERCEL_TEAM_ID", VERCEL_TEAM_ID)
    project_id = get_config("VERCEL_PROJECT_ID", VERCEL_PROJECT_ID)
    project_name = get_config("VERCEL_PROJECT_NAME", VERCEL_PROJECT_NAME)
    prod_url = get_config("VERCEL_PROD_URL", VERCEL_PROD_URL)
    if not token:
        return {"ok": False, "mode": mode, "error": "尚未設定 VERCEL_TOKEN（請於環境變數或根目錄 .env.local 設定 VERCEL_TOKEN=...）"}
    if not project_id:
        return {"ok": False, "mode": mode, "error": "尚未設定 VERCEL_PROJECT_ID（請於環境變數或 .env.local 設定）"}

    team_q = f"teamId={urllib.parse.quote(team_id)}" if team_id else ""

    items = []
    for root, dirs, filenames in os.walk(PORTAL_DIR):
        dirs[:] = [d for d in dirs if d not in DEPLOY_EXCLUDE_DIRS]
        for fn in filenames:
            if fn == ".env" or fn.startswith(".env."):
                continue
            ext = os.path.splitext(fn)[1].lower()
            if ext in DEPLOY_EXCLUDE_EXTS:
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, PORTAL_DIR).replace("\\", "/")
            if rel in DEPLOY_EXCLUDE_FILES or fn in DEPLOY_EXCLUDE_FILES:
                continue
            with open(full, "rb") as f:
                data = f.read()
            # Strip automation-studio script/nav from index.html when deploying to Vercel
            if rel == "index.html":
                txt = data.decode("utf-8")
                txt = re.sub(r'\s*<script\s+src="assets/automation-studio\.js"\s*></script>', "", txt)
                data = txt.encode("utf-8")
            items.append((rel, sha1_bytes(data), len(data), data))

    client = _VercelKeepAliveClient(token)
    files_path = f"/v2/files?{team_q}" if team_q else "/v2/files"
    dep_create_q = f"{team_q}&skipAutoDetectionConfirmation=1" if team_q else "skipAutoDetectionConfirmation=1"
    dep_create_path = f"/v13/deployments?{dep_create_q}"

    manifest_files = [{"file": rel, "sha": sha, "size": size} for rel, sha, size, _ in items]
    sha_to_item = {}
    for it in items:
        sha_to_item.setdefault(it[1], it)

    def upload_one(it):
        rel, sha, size, data = it
        status, raw = client.request(
            "POST",
            files_path,
            body=data,
            headers={
                "Content-Type": "application/octet-stream",
                "x-vercel-digest": sha,
            },
            timeout=90,
            retries=4,
        )
        if status not in (200, 201, 409):
            msg = raw.decode("utf-8", errors="replace")[:200]
            raise RuntimeError(f"Upload {rel} HTTP {status}: {msg}")
        return sha

    try:
        payload = {
            "name": project_name,
            "project": project_id,
            "projectSettings": {"framework": None},
            "files": manifest_files,
        }
        if mode == "prod":
            payload["target"] = "production"
        payload_bytes = json.dumps(payload).encode("utf-8")

        # 1. 先送輕量檔案清單 (manifest-first)，只上傳 Vercel 尚未快取的新增/異動 SHA
        dep = None
        uploaded_count = 0
        for round_idx in range(3):
            status, raw = client.request(
                "POST",
                dep_create_path,
                body=payload_bytes,
                headers={"Content-Type": "application/json"},
                timeout=60,
                retries=4,
            )
            resp_obj = json.loads(raw.decode("utf-8", errors="replace") or "{}")
            if status in (200, 201) and resp_obj.get("id"):
                dep = resp_obj
                break

            err_info = resp_obj.get("error") if isinstance(resp_obj.get("error"), dict) else {}
            missing = err_info.get("missing") or resp_obj.get("missing")
            if status == 400 and (err_info.get("code") == "missing_files" or missing) and round_idx < 2:
                missing_list = [sha_to_item[s] for s in (missing or []) if s in sha_to_item]
                if not missing_list:
                    missing_list = list(sha_to_item.values())
                with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
                    for _ in ex.map(upload_one, missing_list):
                        uploaded_count += 1
                continue

            err_msg = err_info.get("message") or raw.decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"Vercel 建立部署失敗 HTTP {status}：{err_msg}")

        if not dep:
            raise RuntimeError("Vercel 部署未能建立（超過重試次數）")

        dep_id = dep["id"]
        dep_url = "https://" + dep["url"]
        deadline = time.time() + 180
        ready_state = "INITIALIZING"
        while time.time() < deadline:
            poll_path = f"/v13/deployments/{dep_id}?{team_q}" if team_q else f"/v13/deployments/{dep_id}"
            status, raw = client.request("GET", poll_path, timeout=30, retries=3)
            if status not in (200, 201):
                time.sleep(3)
                continue
            info = json.loads(raw.decode("utf-8", errors="replace") or "{}")
            ready_state = info.get("readyState") or info.get("state")
            if ready_state == "READY":
                break
            if ready_state in ("ERROR", "CANCELED"):
                raise RuntimeError(f"Vercel build ended in {ready_state}")
            time.sleep(3)

        cached_count = max(0, len(sha_to_item) - uploaded_count)
        live_url = (prod_url or dep_url) if mode == "prod" else dep_url
        live_page_url = (live_url.rstrip("/") + generated_page_url) if generated_page_url else None
        dur = round(time.time() - t0, 1)
        result = {
            "ok": True,
            "mode": mode,
            "reason": reason,
            "deploymentId": dep_id,
            "liveUrl": live_url,
            "livePageUrl": live_page_url,
            "durationSec": dur,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
            "logs": (
                f"Manifest {len(manifest_files)} files, uploaded {uploaded_count} new/changed "
                f"({cached_count} cached on Vercel, api/* intact, .env/local excluded). State={ready_state}."
            ),
        }
    except Exception as e:
        result = {
            "ok": False,
            "mode": mode,
            "reason": reason,
            "error": str(e),
            "durationSec": round(time.time() - t0, 1),
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        }
    finally:
        client.close_all()

    hist = read_json_file(DEPLOY_HISTORY_PATH, [])
    hist.insert(0, result)
    write_json_file(DEPLOY_HISTORY_PATH, hist[:20])
    return result


# ---------------------------------------------------------------------------
# HTTP Request Handler
# ---------------------------------------------------------------------------
class PortableHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PORTAL_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        ln = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(ln) if ln > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/automation/health":
            try:
                import pypdf as _pypdf  # noqa: F401
                pypdf_ok = True
            except Exception:
                pypdf_ok = False
            tok = get_vercel_token()
            proj_id = get_config("VERCEL_PROJECT_ID", VERCEL_PROJECT_ID)
            return self.send_json({
                "ok": True,
                "pid": os.getpid(),
                "portalDir": PORTAL_DIR,
                "portalExists": os.path.isdir(PORTAL_DIR),
                "courseDataExists": os.path.isfile(COURSE_DATA_PATH),
                "pypdfAvailable": pypdf_ok,
                "vercelLinked": bool(tok and proj_id),
                "generatedCount": len(read_json_file(GEN_INDEX_PATH, [])),
                "classroomSourceUrl": get_config("CLASSROOM_SOURCE_URL", CLASSROOM_SOURCE_URL),
                "studioUiReady": os.path.isfile(AUTOMATION_STUDIO_JS_PATH),
            })

        if path == "/_automation/automation-studio.js":
            js_path = AUTOMATION_STUDIO_JS_PATH
            if not os.path.isfile(js_path):
                js_path = os.path.join(PORTAL_DIR, "assets", "automation-studio.js")
            if not os.path.isfile(js_path):
                return self.send_json({"ok": False, "error": "automation_studio.js not found"}, status=404)
            with open(js_path, "rb") as f:
                raw = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path in ("/", "/index.html"):
            index_path = os.path.join(PORTAL_DIR, "index.html")
            if os.path.isfile(index_path) and os.path.isfile(AUTOMATION_STUDIO_JS_PATH):
                with open(index_path, "r", encoding="utf-8") as f:
                    html_txt = f.read()
                inject_tag = '<script src="/_automation/automation-studio.js"></script>'
                if inject_tag not in html_txt and 'assets/automation-studio.js' not in html_txt:
                    if '<script src="assets/app.js"></script>' in html_txt:
                        html_txt = html_txt.replace(
                            '<script src="assets/app.js"></script>',
                            f'{inject_tag}\n  <script src="assets/app.js"></script>',
                            1,
                        )
                    elif "</body>" in html_txt:
                        html_txt = html_txt.replace("</body>", f"  {inject_tag}\n</body>", 1)
                raw = html_txt.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

        if path == "/api/automation/local-pdfs":
            pdfs = []
            for root, _, fns in os.walk(PORTAL_DIR):
                for fn in fns:
                    if fn.lower().endswith(".pdf"):
                        full = os.path.join(root, fn)
                        rel = os.path.relpath(full, PORTAL_DIR).replace("\\", "/")
                        pdfs.append({"relPath": rel, "sizeBytes": os.path.getsize(full)})
            pdfs.sort(key=lambda x: x["relPath"])
            return self.send_json({"ok": True, "pdfs": pdfs})

        if path == "/api/automation/local-pptx":
            return self.send_json({"ok": True, "pptx": list_local_pptx(), "suggestedDay": latest_day_num()})

        if path == "/api/automation/generated":
            return self.send_json({"ok": True, "items": read_json_file(GEN_INDEX_PATH, [])})

        if path == "/api/automation/deploy/status":
            has_api = os.path.isdir(os.path.join(PORTAL_DIR, "api"))
            tok = get_vercel_token()
            proj_id = get_config("VERCEL_PROJECT_ID", VERCEL_PROJECT_ID)
            proj_name = get_config("VERCEL_PROJECT_NAME", VERCEL_PROJECT_NAME)
            return self.send_json({
                "ok": True,
                "account": "Token 已設定 (Vercel REST API)" if tok else "尚未設定 VERCEL_TOKEN",
                "targetProject": proj_name,
                "linked": bool(tok and proj_id),
                "hasVercelIgnore": os.path.isfile(os.path.join(PORTAL_DIR, ".vercelignore")),
                "hasApiDir": has_api,
                "apiWarning": "" if has_api else "缺少 api/ 目錄，請勿直接推送正式站",
                "history": read_json_file(DEPLOY_HISTORY_PATH, []),
            })

        if path == "/api/automation/scan":
            source = (qs.get("source") or [CLASSROOM_SOURCE_URL])[0]
            try:
                return self.send_json(scan_remote_source(source))
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)}, status=500)

        return super().do_GET()

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/automation/generated":
            slug = (urllib.parse.parse_qs(parsed.query).get("slug") or [""])[0]
            items = read_json_file(GEN_INDEX_PATH, [])
            kept = []
            for it in items:
                if it.get("slug") == slug:
                    try:
                        p = safe_join_portal(it.get("relPath", ""))
                        if os.path.isfile(p):
                            os.remove(p)
                        for key in ("mediaDir", "companionDir"):
                            if not it.get(key):
                                continue
                            md = safe_join_portal(it[key])
                            if os.path.isdir(md) and md.startswith(os.path.abspath(GENERATED_DIR)):
                                for fn in os.listdir(md):
                                    os.remove(os.path.join(md, fn))
                                os.rmdir(md)
                    except Exception:
                        pass
                else:
                    kept.append(it)
            removed = [it for it in items if it.get("slug") == slug]
            write_json_file(GEN_INDEX_PATH, kept)
            if removed:
                try:  # 一併移除課程導航中指向該頁的資源，避免留下失效連結
                    prefix, data, suffix = load_course_data()
                    dead = {it.get("relPath") for it in removed}
                    changed = False
                    for d in data.get("days", []):
                        before = len(d.get("resources", []))
                        d["resources"] = [r for r in d.get("resources", []) if r.get("relPath") not in dead]
                        changed = changed or len(d["resources"]) != before
                    if changed:
                        save_course_data(prefix, data, suffix)
                except Exception:
                    pass
            return self.send_json({"ok": True})
        return self.send_json({"ok": False, "error": "Not found"}, status=404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            body = self.read_json_body()
        except Exception as e:
            return self.send_json({"ok": False, "error": f"JSON 格式錯誤：{e}"}, status=400)

        try:
            if path == "/api/automation/diff":
                source = body.get("source", CLASSROOM_SOURCE_URL).rstrip("/") + "/"
                rel = body.get("relPath", "")
                local_path = safe_join_portal(rel)
                local_lines = open(local_path, "r", encoding="utf-8", errors="replace").read().splitlines() if os.path.isfile(local_path) else []
                rbytes, _ = http_fetch_bytes(urllib.parse.urljoin(source, urllib.parse.quote(rel)), timeout=15)
                remote_lines = rbytes.decode("utf-8", errors="replace").splitlines()
                out_lines = []
                added = removed = 0
                for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, local_lines, remote_lines).get_opcodes():
                    if tag == "equal":
                        for l in local_lines[i1:i2]:
                            out_lines.append({"type": "eq", "text": l})
                    elif tag in ("delete", "replace"):
                        for l in local_lines[i1:i2]:
                            out_lines.append({"type": "del", "text": l})
                            removed += 1
                    if tag in ("insert", "replace"):
                        for l in remote_lines[j1:j2]:
                            out_lines.append({"type": "add", "text": l})
                            added += 1
                return self.send_json({"ok": True, "relPath": rel, "added": added, "removed": removed, "lines": out_lines})

            if path == "/api/automation/sync":
                source = body.get("source", CLASSROOM_SOURCE_URL).rstrip("/") + "/"
                rel_paths = body.get("relPaths") or []
                synced = []
                for rel in rel_paths:
                    dest = safe_join_portal(rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    rbytes, _ = http_fetch_bytes(urllib.parse.urljoin(source, urllib.parse.quote(rel)), timeout=20)
                    with open(dest, "wb") as f:
                        f.write(rbytes)
                    synced.append(rel)
                cu = sync_local_course_data()
                return self.send_json({"ok": True, "synced": synced, "courseUpdate": cu})

            if path == "/api/automation/sync-local":
                return self.send_json(sync_local_course_data())

            if path == "/api/automation/parse-pdf":
                if body.get("base64"):
                    b64 = body["base64"].split(",", 1)[-1]
                    pdf_bytes = base64.b64decode(b64)
                    fname = body.get("fileName") or "upload.pdf"
                elif body.get("relPath"):
                    p = safe_join_portal(body["relPath"])
                    pdf_bytes = open(p, "rb").read()
                    fname = os.path.basename(p)
                else:
                    return self.send_json({"ok": False, "error": "未提供 PDF 檔案"}, status=400)

                res = parse_pdf_bytes_and_generate(
                    pdf_bytes,
                    fname,
                    title=body.get("title", ""),
                    target_day_num=int(body.get("targetDayNum") or 10),
                    add_to_course=bool(body.get("addToCourse", True)),
                )
                auto_deploy = body.get("autoDeploy", "none")
                if auto_deploy in ("preview", "prod"):
                    res["deployResult"] = run_vercel_deploy(
                        mode=auto_deploy,
                        reason=f"PDF 詳解自動部署：{res['record']['title']}",
                        generated_page_url=res["record"]["url"],
                    )
                return self.send_json(res)

            if path == "/api/automation/parse-pptx":
                title = body.get("title", "")
                day = int(body["targetDayNum"]) if body.get("targetDayNum") else None
                add = bool(body.get("addToCourse", True))
                if body.get("base64"):
                    fname = os.path.basename(body.get("fileName") or "upload.pptx")
                    if not fname.lower().endswith(".pptx"):
                        return self.send_json({"ok": False, "error": "只支援 .pptx（PowerPoint 2007 以後格式）"}, status=400)
                    data = base64.b64decode(body["base64"].split(",", 1)[-1])
                    companion = os.path.join(PORTAL_DIR, f"day{day}") if day else None
                    uploads = []
                    for cf in (body.get("companions") or [])[:COMPANION_MAX_FILES * 2]:
                        try:
                            raw = base64.b64decode(str(cf.get("base64", "")).split(",", 1)[-1])
                            uploads.append({"fileName": cf.get("fileName", ""), "code": raw.decode("utf-8", errors="replace")})
                        except Exception:
                            continue
                    res = parse_pptx_bytes_and_generate(data, fname, title=title, target_day_num=day,
                                                        add_to_course=add, companion_dir=companion,
                                                        companion_uploads=uploads)
                elif body.get("relPath"):
                    res = generate_pptx_from_local(body["relPath"], title=title, target_day_num=day, add_to_course=add)
                else:
                    return self.send_json({"ok": False, "error": "未提供 PPTX 檔案"}, status=400)
                auto_deploy = body.get("autoDeploy", "none")
                if auto_deploy in ("preview", "prod"):
                    res["deployResult"] = run_vercel_deploy(
                        mode=auto_deploy,
                        reason=f"PPTX 心智圖教學自動部署：{res['record']['title']}",
                        generated_page_url=res["record"]["url"],
                    )
                return self.send_json(res)

            if path == "/api/automation/parse-all-pptx":
                results, errors = [], []
                for it in list_local_pptx():
                    try:
                        results.append(generate_pptx_from_local(it["relPath"], add_to_course=bool(body.get("addToCourse", True)))["record"])
                    except Exception as e:
                        errors.append({"relPath": it["relPath"], "error": str(e)})
                return self.send_json({"ok": True, "records": results, "errors": errors})

            if path == "/api/automation/deploy":
                res = run_vercel_deploy(
                    mode=body.get("mode", "preview"),
                    reason=body.get("reason", "Portable 手動部署"),
                    generated_page_url=body.get("generatedPageUrl"),
                )
                return self.send_json(res)

            if path == "/api/automation/daily-pipeline":
                source = body.get("source", CLASSROOM_SOURCE_URL)
                scan = scan_remote_source(source)
                to_sync = [x["relPath"] for x in scan["items"] if x["status"] in ("new", "modified") and x["selectable"]]
                for rel in to_sync:
                    dest = safe_join_portal(rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    rbytes, _ = http_fetch_bytes(urllib.parse.urljoin(source.rstrip("/") + "/", urllib.parse.quote(rel)), timeout=20)
                    with open(dest, "wb") as f:
                        f.write(rbytes)
                sync_local_course_data()
                parsed_pages = []
                if body.get("parsePdfs", True):
                    for rel in to_sync:
                        if rel.lower().endswith(".pdf"):
                            m = re.match(r"day(\d+)/", rel, re.I)
                            dnum = int(m.group(1)) if m else 10
                            p = safe_join_portal(rel)
                            r = parse_pdf_bytes_and_generate(open(p, "rb").read(), os.path.basename(p), target_day_num=dnum, add_to_course=True)
                            parsed_pages.append(r["record"])
                if body.get("parsePptx", True):
                    for rel in to_sync:
                        if rel.lower().endswith(".pptx"):
                            parsed_pages.append(generate_pptx_from_local(rel, add_to_course=True)["record"])
                dep_res = None
                dmode = body.get("deployMode", "none")
                if dmode in ("preview", "prod"):
                    dep_res = run_vercel_deploy(mode=dmode, reason="每日全自動流水線部署")
                return self.send_json({"ok": True, "syncedCount": len(to_sync), "parsedPages": parsed_pages, "deployResult": dep_res})

            return self.send_json({"ok": False, "error": f"未知路徑：{path}"}, status=404)
        except Exception as e:
            return self.send_json({"ok": False, "error": str(e)}, status=500)


def pick_port(preferred=5588):
    for p in range(preferred, preferred + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


def run_cli_tasks(argv):
    """命令列自動化（不啟動伺服器）：
      --build-pptx "路徑.pptx" [--day=11] [--title=標題] [--no-course]
      --build-all-pptx             解析 portal/day*/ 內所有 .pptx
      --build-pdf  "路徑.pdf"  [--day=14] [--title=標題] [--no-course]
    回傳 True 表示已處理 CLI 任務。"""
    opts, pos = {}, []
    it = iter(argv)
    for a in it:
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            opts[k] = v
        elif a in ("--build-pptx", "--build-pdf", "--day", "--title"):
            opts[a[2:]] = next(it, "")
        elif a.startswith("--"):
            opts[a[2:]] = True
        else:
            pos.append(a)
    if "build-pdf" in opts:
        src = opts["build-pdf"] if isinstance(opts["build-pdf"], str) and opts["build-pdf"] else (pos[0] if pos else "")
        if not src or not os.path.isfile(src):
            print(f"[ERROR] 找不到 PDF 檔案：{src}", flush=True)
            sys.exit(2)
        day = int(opts["day"]) if opts.get("day") else day_num_from_path(os.path.abspath(src))
        with open(src, "rb") as f:
            data = f.read()
        res = parse_pdf_bytes_and_generate(
            data,
            os.path.basename(src),
            title=opts.get("title", "") if isinstance(opts.get("title"), str) else "",
            target_day_num=day or latest_day_num(),
            add_to_course="no-course" not in opts,
        )
        rec = res["record"]
        print(json.dumps({
            "ok": True,
            "title": rec["title"],
            "file": rec["relPath"],
            "url": rec["url"],
            "pages": rec["numPages"],
            "docMode": rec.get("docMode"),
            "steps": rec.get("stepCount"),
            "svgs": rec.get("svgCount"),
            "codeBlocks": rec.get("codeBlockCount"),
            "explainedLines": rec.get("totalExplainedLines"),
            "quiz": rec.get("quizCount"),
            "course": res["courseRegistration"],
        }, ensure_ascii=False, indent=2), flush=True)
        return True
    if "build-all-pptx" in opts:
        out = []
        for item in list_local_pptx():
            r = generate_pptx_from_local(item["relPath"], add_to_course="no-course" not in opts)["record"]
            out.append({"source": item["relPath"], "url": r["url"], "concepts": len(r["concepts"]), "quiz": r["quizCount"]})
        print(json.dumps({"ok": True, "generated": out}, ensure_ascii=False, indent=2), flush=True)
        return True
    if "build-pptx" in opts:
        src = opts["build-pptx"] if isinstance(opts["build-pptx"], str) and opts["build-pptx"] else (pos[0] if pos else "")
        if not src or not os.path.isfile(src):
            print(f"[ERROR] 找不到 PPTX 檔案：{src}", flush=True)
            sys.exit(2)
        day = int(opts["day"]) if opts.get("day") else day_num_from_path(os.path.abspath(src))
        with open(src, "rb") as f:
            data = f.read()
        res = parse_pptx_bytes_and_generate(
            data, os.path.basename(src), title=opts.get("title", "") if isinstance(opts.get("title"), str) else "",
            target_day_num=day, add_to_course="no-course" not in opts,
            companion_dir=os.path.dirname(os.path.abspath(src)),
        )
        rec = res["record"]
        print(json.dumps({"ok": True, "title": rec["title"], "file": rec["relPath"], "url": rec["url"],
                          "slides": rec["numPages"], "concepts": rec["concepts"], "quiz": rec["quizCount"],
                          "companions": res["preview"]["companions"], "course": res["courseRegistration"]},
                         ensure_ascii=False, indent=2), flush=True)
        return True
    return False


def main():
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if run_cli_tasks(sys.argv[1:]):
        return
    no_browser = ("--no-browser" in sys.argv) or (os.environ.get("NO_BROWSER") == "1")
    port = pick_port(5588)
    for arg in sys.argv[1:]:
        if arg.startswith("--port="):
            port = int(arg.split("=", 1)[1])

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), PortableHandler)
    actual_port = httpd.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/#automation"
    print("=" * 64, flush=True)
    print("  JAVA共學趣｜Portable 自動化同步 & PDF 逐行詳解教學中心", flush=True)
    print("=" * 64, flush=True)
    print(f"  伺服器網址：{url}", flush=True)
    print(f"  教材資料夾：{PORTAL_DIR}", flush=True)
    print(f"  Vercel Token：{'已載入' if get_vercel_token() else '未設定（僅限本機操作，若需一鍵部署請設 .env.local）'}", flush=True)
    print("  按 Ctrl + C 即可安全關閉伺服器。", flush=True)
    print("=" * 64, flush=True)

    def _handle_sigterm(signum, frame):
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    try:
        signal.signal(signal.SIGTERM, _handle_sigterm)
    except Exception:
        pass

    if not no_browser:
        threading.Timer(0.9, lambda: webbrowser.open(url)).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        print("\n已停止 Portable 自動化伺服器。", flush=True)
        httpd.server_close()


if __name__ == "__main__":
    main()
