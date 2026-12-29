#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JAVA共學趣｜PDF 智慧生成引擎（Lab 25 完全步驟 ＋ 新手完全圖解版模式）

以 day14/Lab25_Visual_Beginner_Guide.html 為核心版型與互動典範，將任意課程 PDF
（實作專題、Swing GUI、OOP 考題／詳解卷、或觀念講義）智慧轉換為單一離線 HTML 互動圖解手冊：
  - Phase A：30 秒全景架構 SVG ＋ Eclipse 6 步零失誤開案精靈 ＋ 3 大核心觀念白話 SVG 圖解
  - Phase B：智慧分步闖關（逐段流程 SVG ＋ 可點擊聚光燈逐行程式碼詳解 ＋ 一鍵複製）
  - Phase C：內建瀏覽器即時單步執行模擬器 ＋ LIVE Stack / Heap / Static SVG 記憶體白板
  - Phase D：1Z0-830 互動自我檢測 ＋ 驗收劇本 ＋ 新手紅字 1 秒急救箱 ＋ 完整程式碼附錄

完全離線、僅依賴 pypdf（讀取 PDF）與標準函式庫，並自動結合 java_teaching_kb.py（24 主題）。
"""

import datetime
import html
import io
import json
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    import java_teaching_kb as KB
except Exception:
    KB = None


# ---------------------------------------------------------------------------
# 1. Enhanced Java Line-by-Line Analyzer & Concept Detector
# ---------------------------------------------------------------------------
def analyze_java_line(line: str, line_no: int):
    t = line.strip()
    if not t or t in ("{", "}", ");"):
        return None
    if t.startswith("//"):
        return {
            "line": line_no, "tag": "單行註解",
            "summary": f"說明註解：{t[2:].strip()[:40]}",
            "detail": f"單行註解（`{t}`），僅供閱讀理解與筆記，編譯器不會執行。",
        }
    if t.startswith("/*") or t.startswith("*") or t.startswith("*/"):
        return {
            "line": line_no, "tag": "多行註解",
            "summary": "區塊註解說明",
            "detail": f"多行註解內容（`{t}`），協助記錄程式邏輯、規則與重點。",
        }
    if t.startswith("package "):
        return {
            "line": line_no, "tag": "套件宣告",
            "summary": f"宣告所屬套件 `{t}`",
            "detail": "必須是 `.java` 檔案的第一行有效敘述，用來對應 `src/` 底下的實體資料夾路徑。",
        }
    if t.startswith("import "):
        return {
            "line": line_no, "tag": "匯入套件",
            "summary": f"匯入外部類別 `{t}`",
            "detail": "引入 JDK 或自訂套件類別，讓下方程式碼可直接寫簡稱而不必寫完整套件名稱（FQCN）。",
        }
    if t.startswith("@"):
        return {
            "line": line_no, "tag": "標註 (Annotation)",
            "summary": f"編譯器標註 `{t}`",
            "detail": "提供編譯器額外檢查（例如 `@Override` 會確保方法簽名完全覆寫父類別或介面方法，避免拼錯字）。",
        }
    if re.match(r"^(public\s+|abstract\s+|final\s+)*(class|interface|enum|record)\s+\w+", t):
        m = re.search(r"\b(class|interface|enum|record)\s+(\w+)", t)
        kind, cname = m.group(1), m.group(2)
        extra = "（繼承/實作宣告）" if ("extends " in t or "implements " in t) else ""
        return {
            "line": line_no, "tag": "類別宣告",
            "summary": f"宣告 {kind} `{cname}`{extra}",
            "detail": f"定義名為 `{cname}` 的 Java 藍圖；若為 `public {kind}`，檔名必須與 `{cname}.java` 完全一致（大小寫也須相同）。",
        }
    if "void main(" in t:
        return {
            "line": line_no, "tag": "程式進入點",
            "summary": "定義程式起點 `main` 方法",
            "detail": "JVM 執行 `java 類別名` 時，會從 `public static void main(String[] args)` 開始由上而下執行。",
        }
    if re.match(r"^(public|private|protected)\s+static\s+(final\s+)?[\w<>\[\]]+\s+\w+", t) and "(" not in t.split("=")[0]:
        return {
            "line": line_no, "tag": "static 類別欄位",
            "summary": f"全場共用欄位：`{t[:46]}`",
            "detail": "加上 `static` 後屬於「類別本身」放在 Method Area，所有物件共用同一份資料，不會因為 `new` 新物件或清除某筆參考而歸零。",
        }
    if re.match(r"^private\s+[\w<>\[\]]+\s+\w+", t) and "(" not in t.split("=")[0]:
        return {
            "line": line_no, "tag": "private 封裝欄位",
            "summary": f"隱藏實例欄位：`{t[:46]}`",
            "detail": "使用 `private` 保護物件內部資料，防止外部隨意改壞數值；外部須透過公開的 Getter / Setter 守門員存取。",
        }
    if re.search(r"\bthis\s*\(", t):
        return {
            "line": line_no, "tag": "建構式串接",
            "summary": "呼叫同類別另一個多載建構式 `this(...)`",
            "detail": "Java 規定 `this(...)` 必須寫在建構式第一行，用來借用完整建構式的初始化邏輯、避免重複程式碼。",
        }
    if re.search(r"\bthis\.\w+\s*=", t):
        return {
            "line": line_no, "tag": "this 關鍵字",
            "summary": "透過 `this.` 設定物件欄位",
            "detail": "當參數與物件欄位同名時，`this.欄位` 明確指向 Heap 中目前這個物件本身的屬性，避免被區域參數遮蔽。",
        }
    if re.search(r"\b(JFrame|JPanel|JButton|JLabel|JTextField|JTextArea)\b", t):
        return {
            "line": line_no, "tag": "Swing 視窗元件",
            "summary": f"建立或宣告 GUI 元件：`{t[:44]}`",
            "detail": "屬於 `javax.swing` 圖形介面元件；搭配 `setBounds(x, y, w, h)` 與 `contentPane.add(...)` 放上視窗。",
        }
    if re.search(r"add(Mouse|Action)Listener|mouseClicked|actionPerformed", t):
        return {
            "line": line_no, "tag": "事件監聽器",
            "summary": f"綁定互動事件：`{t[:44]}`",
            "detail": "事件驅動核心：當使用者點擊按鈕時，Swing 事件派發執行緒（EDT）會自動回呼這段程式碼。",
        }
    if re.search(r"\.matches\s*\(", t):
        return {
            "line": line_no, "tag": "格式防呆 (Regex)",
            "summary": f"以正規表示式驗證輸入：`{t[:44]}`",
            "detail": "在轉型成數字之前先做 `.matches(...)` 安檢，避免使用者輸入空白、文字或非法符號造成 `NumberFormatException` 當機。",
        }
    if re.search(r"\.(getText|setText)\s*\(", t):
        act = "讀取輸入框文字" if "getText" in t else "將結果文字更新到畫面"
        return {
            "line": line_no, "tag": "UI 文字讀寫",
            "summary": f"{act}：`{t[:44]}`",
            "detail": "`getText().trim()` 取出使用者輸入並去頭尾空白；`setText(...)` 把 Model 計算出的結果顯示到視窗。",
        }
    if "System.out.print" in t:
        return {
            "line": line_no, "tag": "標準輸出",
            "summary": "將結果印出至終端機（Console）",
            "detail": "`System.out.println` 印出後會自動換行；`print` 則停在同一行等待後續輸出或輸入。",
        }
    if "Scanner" in t and "new " in t:
        return {
            "line": line_no, "tag": "建立輸入物件",
            "summary": "建立 `Scanner` 讀取鍵盤輸入",
            "detail": "連結標準輸入流 `System.in`，之後可用 `nextInt()`、`next()`、`nextDouble()` 讀取使用者資料。",
        }
    if re.search(r"\.equals\s*\(", t):
        return {
            "line": line_no, "tag": "內容比較 (.equals)",
            "summary": "使用 `.equals()` 比對物件內容值",
            "detail": "物件（`String`、`Integer`、`Double` 等）用 `==` 比的是記憶體位址；比內容相等一律改用 `.equals()`。",
        }
    if re.match(r"^(else\s+)?if\s*\(", t):
        return {
            "line": line_no, "tag": "條件判斷",
            "summary": f"條件分支 `{t[:46]}`",
            "detail": "括號內布林條件成立時才進入此區塊；多級門檻判斷應注意順序，防呆條件通常寫在最前面提早 `return`。",
        }
    if t.startswith("else"):
        return {
            "line": line_no, "tag": "保底分支",
            "summary": "其餘情況執行 `else` 區塊",
            "detail": "當上方所有 `if / else if` 條件皆不成立時執行此保底邏輯。",
        }
    if t.startswith("switch"):
        return {
            "line": line_no, "tag": "多向分支",
            "summary": "以 `switch` 依固定代號分流",
            "detail": "傳統 `case` 結尾記得加 `break;` 避免貫穿（fall-through）執行到下一個選項。",
        }
    if t.startswith("for") or t.startswith("while") or t.startswith("do"):
        return {
            "line": line_no, "tag": "迴圈控制",
            "summary": f"重複執行區塊 `{t[:46]}`",
            "detail": "重複執行區塊內敘述直到條件為 `false`；請確認迴圈內有正確更新計數器或設好 `break` 終止條件。",
        }
    if t.startswith("break") or t.startswith("continue"):
        return {
            "line": line_no, "tag": "流程跳轉",
            "summary": f"跳轉控制 `{t}`",
            "detail": "`break` 會立即結束迴圈（或跳出指定標籤外層）；`continue` 則跳過本輪剩餘程式進入下一輪。",
        }
    if t.startswith("return"):
        return {
            "line": line_no, "tag": "回傳結果",
            "summary": f"回傳值給呼叫端 `{t[:46]}`",
            "detail": "結束目前方法並將計算結果交回呼叫端參與後續運算、判斷或輸出。",
        }
    if re.match(r"^(public|private|protected)?\s*[A-Z]\w*\s*\([^;]*\)\s*\{?$", t) and "new " not in t:
        return {
            "line": line_no, "tag": "建構式 (Constructor)",
            "summary": f"定義建構式 `{t[:46]}`",
            "detail": "名稱與類別完全相同且沒有回傳型別；在 `new 類別(...)` 時自動執行，負責初始化物件欄位。",
        }
    if re.search(r"\bnew\s+[A-Z]\w*\s*[\(<]", t):
        return {
            "line": line_no, "tag": "建立物件 (new)",
            "summary": f"在 Heap 配置新物件：`{t[:45]}`",
            "detail": "透過 `new` 在 Heap 記憶體建立獨立物件實例並呼叫建構式完成初始化，再將位址回傳給 Stack 變數。",
        }
    if re.match(r"^(public|private|protected)?\s*(static\s+)?(final\s+)?(void|int|double|float|long|boolean|String|char|short|byte|Integer|Double|Object|[A-Z]\w*)\s+\w+\s*\(", t):
        return {
            "line": line_no, "tag": "方法定義",
            "summary": f"定義方法 `{t[:48]}`",
            "detail": "封裝可重複呼叫的功能；`void` 代表只執行動作不回傳，其他型別則須用 `return` 回傳對應型別的值。",
        }
    if re.match(r"^(final\s+)?(int|double|float|long|boolean|String|char|short|byte|LocalDate|Double|Integer|Boolean|var)\b", t):
        return {
            "line": line_no, "tag": "變數／欄位宣告",
            "summary": f"宣告資料：`{t[:48]}`",
            "detail": "配置指定型別的變數或物件欄位；類別欄位會自動賦預設值（0 / null / false），方法內區域變數則須手動初始化。",
        }
    if t.startswith("try") or t.startswith("catch") or t.startswith("finally"):
        return {
            "line": line_no, "tag": "例外處理",
            "summary": f"例外保護區塊：`{t[:44]}`",
            "detail": "攔截執行時期錯誤（如轉型失敗或 I/O 異常），避免程式直接崩潰。",
        }
    return {
        "line": line_no, "tag": "敘述與運算",
        "summary": f"執行：`{t[:48]}`",
        "detail": f"依序執行此行運算、賦值或方法呼叫：`{t}`。",
    }


def detect_concepts(code: str):
    concepts = []
    checks = [
        ("物件導向類別設計", r"\b(class|interface|enum|record)\s+\w+"),
        ("Static 類別共用欄位", r"\bstatic\s+(?!void\s+main\b)(?:final\s+)?[\w<>\[\]]+\s+\w+"),
        ("封裝 (private / Getter / Setter)", r"\bprivate\b|\bget[A-Z]\w*\s*\(|\bset[A-Z]\w*\s*\("),
        ("Swing GUI 視窗與事件", r"\b(JFrame|JPanel|JButton|JTextField|JTextArea|MouseAdapter|ActionListener)\b"),
        ("建構式與多載", r"\bthis\s*\(|^\s*(?:public|private|protected)?\s*[A-Z]\w*\s*\([^;]*\)\s*\{"),
        ("main 進入點", r"void\s+main\s*\("),
        ("物件實例化 (new)", r"\bnew\s+[A-Z]\w*\s*\("),
        ("this 關鍵字與串接", r"\bthis[\.\(]"),
        ("包裝類別與轉型", r"\b(Double|Integer|Boolean|parseInt|parseDouble|valueOf)\b"),
        ("正規表示式防呆 (.matches)", r"\.matches\s*\("),
        ("內容比較 (.equals)", r"\.equals\s*\("),
        ("Scanner 鍵盤輸入", r"\bScanner\b"),
        ("條件判斷 (if / switch)", r"\b(if|switch)\s*\("),
        ("迴圈控制 (for / while)", r"\b(for|while)\s*\("),
        ("有回傳值方法 (return)", r"\breturn\b"),
        ("標準輸出 (System.out)", r"System\.out\."),
    ]
    for label, pat in checks:
        if re.search(pat, code, re.M):
            concepts.append(label)
    return concepts or ["Java 基礎語法"]


# ---------------------------------------------------------------------------
# 2. Smart PDF Content & Code Block Extractor
# ---------------------------------------------------------------------------
_JAVA_START_RE = re.compile(
    r"^\s*(?:@Override\b|package\s+\w|import\s+\w|(?:public|private|protected|abstract|final)\s+"
    r"(?:static\s+)?(?:final\s+)?(?:class|interface|enum|record|void|int|double|float|long|boolean|String|char|short|byte|Integer|Double|[A-Z]\w*)\b"
    r"|class\s+\w+|static\s+|void\s+|(?:int|double|float|long|boolean|String|char|short|byte|Integer|Double|Scanner|JFrame|JPanel|JButton|JLabel|JTextField|JTextArea)\b"
    r"|System\.out\.|if\s*\(|else\b|for\s*\(|while\s*\(|do\s*\{|switch\s*\(|case\s+|default\s*:|return\b|break\b|continue\b|this[\.\(]|super[\.\(]|new\s+[A-Z]\w*|try\s*\{|catch\s*\(|\{|\}|//|/\*)"
)

_QUESTION_HDR_RE = re.compile(r"^\s*(?:第\s*0*(\d+)\s*題|Question\s*0*(\d+)|Q0*(\d+)[\.\:：\s])", re.I)
_CHOICE_RE = re.compile(r"^\s*([A-F])\s*[\.．、\)]\s*(.+)$")


def _looks_like_code_continuation(ln: str, cur_len: int) -> bool:
    s = ln.strip()
    if not s:
        return False
    if _QUESTION_HDR_RE.match(s) or _CHOICE_RE.match(s):
        return False
    if _JAVA_START_RE.match(ln):
        return True
    if cur_len > 0:
        # Lines that are clearly part of an ongoing Java statement or block
        if re.search(r"[;{}()=<>]|\+\+|--|\+=|-=|\*=|/=|\.\w+\(", s):
            # Exclude pure Chinese prose sentences that just happen to contain parentheses
            ascii_ratio = sum(1 for ch in s if ord(ch) < 128) / max(len(s), 1)
            if ascii_ratio >= 0.45:
                return True
    return False


def _extract_class_names(code: str):
    return re.findall(r"\b(?:class|interface|enum|record)\s+([A-Za-z_]\w*)", code)


def extract_code_blocks_from_text(pages_text):
    """兼容 portable_server.py 原簽名，同時回傳更精準的結構化章節、題目與程式碼區塊。"""
    sections = []
    all_concepts = []
    total_explained = 0
    code_count = 0

    for idx, ptext in enumerate(pages_text, start=1):
        norm_text = ptext.replace("\r\n", "\n").replace("\r", "\n")
        lines = [ln.rstrip() for ln in norm_text.split("\n")]
        heading = f"第 {idx} 頁重點"
        q_num = None
        choices = []
        prose_lines = []

        for ln in lines[:12]:
            s = ln.strip()
            qm = _QUESTION_HDR_RE.match(s)
            if qm and q_num is None:
                q_num = int(next(g for g in qm.groups() if g))
                heading = f"第 {q_num:02d} 題"
                rest = s[qm.end():].strip(" ：:|-")
                if rest:
                    heading = f"第 {q_num:02d} 題｜{rest[:48]}"
                break
        if q_num is None:
            for ln in lines[:10]:
                s = ln.strip()
                if len(s) >= 3 and not _JAVA_START_RE.match(ln) and not re.match(r"^\d+$", s):
                    if not re.match(r"^(CodeByX|題目卷|答案詳解)\s*\d*$", s):
                        heading = s[:64]
                        break

        blocks = []
        cur = []

        def flush_block():
            nonlocal code_count, total_explained
            # Trim trailing blank lines
            while cur and not cur[-1].strip():
                cur.pop()
            if len(cur) >= 3:
                code_str = "\n".join(cur)
                # Ensure it actually looks like Java (has braces, semicolons, or class/method syntax)
                if re.search(r"[;{}]|\bclass\s+\w+|\bvoid\s+\w+|\bpublic\b|\bSystem\.out", code_str):
                    lbl = [x for x in (analyze_java_line(l, i + 1) for i, l in enumerate(cur)) if x]
                    cpts = detect_concepts(code_str)
                    for c in cpts:
                        if c not in all_concepts:
                            all_concepts.append(c)
                    code_count += 1
                    total_explained += len(lbl)
                    classes = _extract_class_names(code_str)
                    btitle = (
                        f"{' / '.join(classes[:2])}.java（區塊 #{code_count}）"
                        if classes else f"程式區塊 #{code_count}"
                    )
                    blocks.append({
                        "id": f"blk_{code_count}",
                        "title": btitle,
                        "classes": classes,
                        "code": code_str,
                        "lineCount": len(cur),
                        "concepts": cpts,
                        "lineByLine": lbl,
                        "page": idx,
                    })
            cur.clear()

        for ln in lines:
            s = ln.strip()
            cm = _CHOICE_RE.match(s)
            if cm and not cur:
                choices.append({"key": cm.group(1), "text": cm.group(2).strip()})
                continue
            if _looks_like_code_continuation(ln, len(cur)):
                cur.append(ln)
            else:
                if cur and not s:
                    # Allow single blank line inside a class/method if next line continues code
                    cur.append("")
                    continue
                flush_block()
                if s and not re.match(r"^\d+$", s):
                    prose_lines.append(s)
        flush_block()

        sections.append({
            "heading": heading,
            "pageStart": idx,
            "questionNum": q_num,
            "choices": choices,
            "prose": prose_lines[:18],
            "rawText": norm_text.strip()[:1600],
            "codeBlocks": blocks,
        })

    return sections, all_concepts, code_count, total_explained


# ---------------------------------------------------------------------------
# 3. Knowledge Base Matching & Smart Mode Detection
# ---------------------------------------------------------------------------
def match_kb_topics(full_text: str, code_text: str, max_topics: int = 6):
    if KB is None or not getattr(KB, "TOPICS", None):
        return []
    scored = []
    combined = (full_text or "")[:120000] + "\n" + (code_text or "")[:80000]
    for topic in KB.TOPICS:
        hits = 0
        for kw in topic.get("keywords", []):
            try:
                found = re.findall(kw, combined)
                if found:
                    hits += min(len(found), 6)
            except re.error:
                continue
        if hits > 0:
            scored.append((hits, -topic.get("order", 100), topic))
    scored.sort(key=lambda x: (-x[0], x[1]))
    picked = [t for _, _, t in scored[:max_topics]]
    if not picked:
        # Sensible defaults for general Java beginners
        default_ids = {"jdk-jre-jvm", "class-object", "new-memory", "methods"}
        picked = [t for t in KB.TOPICS if t.get("id") in default_ids][:4]
    return picked


def detect_document_mode(full_text: str, sections, all_code: str):
    q_pages = sum(1 for s in sections if s.get("questionNum") is not None or len(s.get("choices", [])) >= 2)
    has_swing = bool(re.search(r"\b(JFrame|JPanel|JButton|JTextField|JTextArea|WindowBuilder|Swing)\b", full_text + "\n" + all_code))
    has_oop = bool(re.search(r"\bclass\s+\w+", all_code))
    total_blocks = sum(len(s["codeBlocks"]) for s in sections)

    if has_swing:
        return {
            "id": "lab_swing",
            "badge": "🖥️ Swing MVC 專題圖解模式",
            "subtitle": "Eclipse WindowBuilder ＋ 物件導向 MVC ＋ 即時記憶體透視",
            "wizardTitle": "🌱 新手零失誤指南：Eclipse ＋ WindowBuilder 六步開案精靈",
        }
    if q_pages >= 2 or re.search(r"(?:題目卷|模擬測驗|答案詳解|答案速查|單選|複選)", full_text[:3000]):
        return {
            "id": "oop_exam",
            "badge": "🎯 考題／詳解深度圖解模式",
            "subtitle": "1Z0-830 級程式判讀步驟 ＋ 逐行追蹤 ＋ Stack／Heap／Static 記憶體白板",
            "wizardTitle": "🌱 新手零失誤指南：Java 考題 6 步黃金追蹤心法（防粗心！）",
        }
    if total_blocks >= 1 and has_oop:
        return {
            "id": "oop_lab",
            "badge": "🧬 Java OOP 實作完全圖解模式",
            "subtitle": "零基礎 Eclipse 開案 ＋ 類別／記憶體圖解 ＋ 逐行聚光燈 ＋ 即時模擬器",
            "wizardTitle": "🌱 新手零失誤指南：Eclipse 2026-12 六步開案精靈",
        }
    return {
        "id": "concept_guide",
        "badge": "📘 觀念講義新手完全圖解模式",
        "subtitle": "章節結構整理 ＋ 白話比喻與 SVG 圖解 ＋ JDK 21 互動模擬與測驗",
        "wizardTitle": "🌱 新手零失誤指南：從零建立第一個 Java 21 練習專案",
    }


def extract_answer_key(full_text: str):
    """擷取類似 '01.B 02.C 05.A,C' 的答案速查表（若有）。"""
    ans_map = {}
    for m in re.finditer(r"\b0*(\d{1,2})\s*\.\s*([A-F](?:\s*,\s*[A-F])*)\b", full_text[:6000]):
        q = int(m.group(1))
        if 1 <= q <= 60:
            ans_map[q] = re.sub(r"\s+", "", m.group(2))
    return ans_map


# ---------------------------------------------------------------------------
# 4. Program Trace Builder (Powers Phase C Live Simulator + SVG Memory Board)
# ---------------------------------------------------------------------------
def build_trace_program(block_id: str, title: str, code: str):
    """將 Java 程式靜態解析為可逐行步進的模擬劇本，驅動瀏覽器 LIVE Stack/Heap/Static SVG 白板。"""
    lines = code.replace("\r\n", "\n").split("\n")
    frames = []
    static_fields = {}
    stack_vars = {}
    heap_objs = {}
    console = []
    obj_seq = 0
    current_class = "Program"

    for idx, raw in enumerate(lines, start=1):
        t = raw.strip()
        if not t or t in ("{", "}", ");") or t.startswith("//") or t.startswith("/*") or t.startswith("*"):
            continue

        note = analyze_java_line(raw, idx) or {"tag": "執行", "summary": t[:46], "detail": t}
        event_msg = note["summary"]

        cm = re.search(r"\bclass\s+(\w+)", t)
        if cm:
            current_class = cm.group(1)

        # Detect static field declaration
        sm = re.match(r"^(?:public|private|protected)?\s*static\s+(?:final\s+)?([\w<>\[\]]+)\s+(\w+)(?:\s*=\s*([^;]+))?;", t)
        if sm and sm.group(2) != "main":
            ftype, fname, fval = sm.group(1), sm.group(2), (sm.group(3) or "").strip()
            default_val = "0" if ftype in ("int", "long", "double", "float", "short", "byte") else ("false" if ftype == "boolean" else "null")
            static_fields[f"{current_class}.{fname}"] = fval if fval else default_val
            event_msg = f"Method Area 配置 static 欄位 {current_class}.{fname} = {static_fields[f'{current_class}.{fname}']}"

        # Detect new object creation: Type var = new ClassName(args);
        nm = re.search(r"(?:[\w<>\[\]]+\s+)?(\w+)\s*=\s*new\s+([A-Z]\w*)\s*\(([^)]*)\)", t)
        if nm:
            vname, cname, cargs = nm.group(1), nm.group(2), nm.group(3).strip()
            obj_seq += 1
            oid = f"@Obj{obj_seq}"
            heap_objs[oid] = {
                "id": oid,
                "className": cname,
                "summary": cargs[:36] if cargs else "預設建構初始化",
                "status": "實例建立完成",
            }
            stack_vars[vname] = {"val": f"→ {oid}", "ref": oid, "type": cname}
            event_msg = f"在 Heap 建立 {cname} 實例 {oid}，Stack 變數 {vname} 指向 {oid}"

        # Detect primitive / String local variable declaration
        elif re.match(r"^(?:final\s+)?(int|long|double|float|boolean|String|char|Integer|Double)\s+(\w+)\s*=\s*([^;]+);", t):
            vm = re.match(r"^(?:final\s+)?(int|long|double|float|boolean|String|char|Integer|Double)\s+(\w+)\s*=\s*([^;]+);", t)
            vtype, vname, vval = vm.group(1), vm.group(2), vm.group(3).strip()
            stack_vars[vname] = {"val": vval[:26], "ref": None, "type": vtype}
            event_msg = f"Stack 配置區域變數 {vtype} {vname} = {vval[:26]}"

        # Detect static increment / update
        elif re.search(r"(\w+)\.(paidCount|count|revenue|total\w*)\s*(\+\+|\+=|=)\s*([^;]*);", t):
            um = re.search(r"(\w+)\.(\w+)\s*(\+\+|\+=|=)\s*([^;]*);", t)
            key = f"{um.group(1)}.{um.group(2)}"
            op, rhs = um.group(3), um.group(4).strip()
            static_fields[key] = f"{op} {rhs}".strip()
            event_msg = f"更新 Method Area 共用欄位 {key} ({static_fields[key]})"

        # Detect field assignment on this or object
        elif re.search(r"\bthis\.(\w+)\s*=\s*([^;]+);", t):
            fm = re.search(r"\bthis\.(\w+)\s*=\s*([^;]+);", t)
            if heap_objs:
                last_oid = list(heap_objs.keys())[-1]
                heap_objs[last_oid]["summary"] = f"{fm.group(1)}={fm.group(2).strip()[:22]}"
            else:
                obj_seq += 1
                oid = f"@This{obj_seq}"
                heap_objs[oid] = {"id": oid, "className": current_class, "summary": f"{fm.group(1)}={fm.group(2).strip()[:22]}", "status": "this 欄位更新"}
                stack_vars["this"] = {"val": f"→ {oid}", "ref": oid, "type": current_class}
            event_msg = f"寫入 Heap 物件欄位 this.{fm.group(1)} = {fm.group(2).strip()[:26]}"

        # Detect System.out.print / println
        pm = re.search(r"System\.out\.print(?:ln)?\s*\((.*)\)\s*;", t)
        if pm:
            expr = pm.group(1).strip()
            # Clean quoted literal preview
            lit = re.sub(r'^"(.*)"$', r"\1", expr)
            console.append(lit[:72])
            event_msg = f"Console 輸出：{lit[:52]}"

        frames.append({
            "line": idx,
            "code": t,
            "tag": note["tag"],
            "summary": note["summary"],
            "detail": note["detail"],
            "event": event_msg,
            "static": dict(list(static_fields.items())[-5:]),
            "stack": {k: dict(v) for k, v in list(stack_vars.items())[-6:]},
            "heap": [dict(v) for v in list(heap_objs.values())[-3:]],
            "console": list(console[-6:]),
        })
        if len(frames) >= 48:
            break

    return {
        "id": block_id,
        "title": title,
        "lines": lines,
        "frames": frames,
    }


# ---------------------------------------------------------------------------
# 5. Dynamic XML-Safe SVG Builders (Lab 25 Visual Language)
# ---------------------------------------------------------------------------
def _esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def _trim(s: str, limit: int = 24) -> str:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return (s[: limit - 1] + "…") if len(s) > limit else s


def svg_system_overview(doc_mode, classes, concepts, kb_topics, stats):
    """Step 00：30 秒看懂全貌系統架構 SVG（對齊 Lab 25 全景圖配色與層次）。"""
    c_left = classes[:4] if classes else [t["title"].split("：")[0][:12] for t in kb_topics[:4]]
    while len(c_left) < 4:
        c_left.append(["語法解析", "記憶體模型", "步驟追蹤", "實作驗收"][len(c_left)])

    mid_items = concepts[:3] if concepts else ["核心 Java 觀念", "逐行語法剖析", "實作防呆驗證"]
    while len(mid_items) < 3:
        mid_items.append("JDK 21 標準實作")

    mode_id = doc_mode["id"]
    col1_hd = "📄 PDF 原始教材結構" if mode_id != "oop_exam" else "📝 考題／解析結構"
    col2_hd = "⚙️ 核心邏輯與觀念引擎" if mode_id != "lab_swing" else "🖥️ View + Controller 視窗層"
    col3_hd = "🧠 JVM 記憶體與學習輸出"

    left_boxes = []
    for i, lbl in enumerate(c_left[:4]):
        y = 92 + i * 30
        left_boxes.append(
            f'<rect x="24" y="{y}" width="132" height="24" rx="6" fill="var(--svg-card)" stroke="var(--border-strong)"/>'
            f'<text x="90" y="{y + 16}" text-anchor="middle" font-size="10.6" font-weight="700" fill="var(--ink)">{_esc(_trim(lbl, 14))}</text>'
        )

    mid_boxes = []
    for i, lbl in enumerate(mid_items[:3]):
        y = 78 + i * 52
        mid_boxes.append(
            f'<rect x="220" y="{y}" width="214" height="44" rx="8" fill="var(--svg-card)" stroke="var(--border-strong)"/>'
            f'<text x="327" y="{y + 19}" text-anchor="middle" font-size="11" font-weight="800" fill="var(--ink)">{i + 1}. {_esc(_trim(lbl, 19))}</text>'
            f'<text x="327" y="{y + 35}" text-anchor="middle" font-size="9.8" fill="var(--svg-subtle)">逐行拆解 ＋ 新手防呆檢查</text>'
        )

    return f'''<svg class="diag-svg" viewBox="0 0 820 260" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="系統架構與學習全景圖">
  <defs>
    <marker id="ov-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0369a1"/></marker>
    <marker id="ov-t" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0f766e"/></marker>
    <marker id="ov-a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#b45309"/></marker>
  </defs>
  <rect x="12" y="48" width="156" height="172" rx="12" fill="#0369a1" fill-opacity="0.10" stroke="#0369a1" stroke-width="1.6"/>
  <text x="90" y="75" text-anchor="middle" font-size="12" font-weight="800" fill="var(--primary)">{_esc(col1_hd)}</text>
  {"".join(left_boxes)}
  <line x1="170" y1="132" x2="202" y2="132" stroke="#0369a1" stroke-width="2.2" marker-end="url(#ov-b)"/>

  <rect x="206" y="22" width="242" height="220" rx="12" fill="#0f766e" fill-opacity="0.09" stroke="#0f766e" stroke-width="1.6"/>
  <text x="327" y="46" text-anchor="middle" font-size="12.5" font-weight="800" fill="var(--teal)">{_esc(col2_hd)}</text>
  <text x="327" y="64" text-anchor="middle" font-size="10.2" fill="var(--svg-subtle)">共 {stats["numPages"]} 頁 · {stats["codeCount"]} 段程式 · {stats["explainedLines"]} 行詳解</text>
  {"".join(mid_boxes)}

  <path d="M 450 102 C 474 102, 474 74, 502 74" fill="none" stroke="#b45309" stroke-width="2" marker-end="url(#ov-a)"/>
  <path d="M 450 162 C 474 162, 474 188, 502 188" fill="none" stroke="#0f766e" stroke-width="2" marker-end="url(#ov-t)"/>

  <rect x="506" y="16" width="302" height="230" rx="12" fill="#0369a1" fill-opacity="0.06" stroke="#0369a1" stroke-width="1.6"/>
  <text x="657" y="38" text-anchor="middle" font-size="12.5" font-weight="800" fill="var(--primary)">{_esc(col3_hd)}</text>
  <rect x="520" y="48" width="274" height="68" rx="9" fill="#b45309" fill-opacity="0.14" stroke="#b45309" stroke-width="1.6"/>
  <text x="657" y="68" text-anchor="middle" font-size="11.2" font-weight="800" fill="var(--amber)">🏛️ Method Area（類別與 static 共用區）</text>
  <text x="657" y="88" text-anchor="middle" font-size="10.2" fill="var(--ink)">存放類別定義、方法位元組碼與 static 共享資料</text>
  <text x="657" y="105" text-anchor="middle" font-size="9.8" fill="var(--amber)">跨物件共用、直到 JVM 關閉才釋放</text>

  <rect x="520" y="126" width="274" height="108" rx="9" fill="#0f766e" fill-opacity="0.10" stroke="#0f766e" stroke-width="1.5"/>
  <text x="657" y="146" text-anchor="middle" font-size="11.2" font-weight="800" fill="var(--teal)">📦 Stack 區域變數 ↔ Heap 物件實例</text>
  <rect x="530" y="156" width="122" height="68" rx="7" fill="var(--svg-card)" stroke="var(--border-strong)"/>
  <text x="591" y="174" text-anchor="middle" font-size="10.6" font-weight="800" fill="var(--primary)">Stack 堆疊</text>
  <text x="591" y="192" text-anchor="middle" font-size="9.8" fill="var(--ink)">區域變數與參考位址</text>
  <text x="591" y="209" text-anchor="middle" font-size="9.5" fill="var(--green)">方法結束即自動釋放</text>
  <rect x="662" y="156" width="122" height="68" rx="7" fill="var(--svg-card)" stroke="var(--border-strong)"/>
  <text x="723" y="174" text-anchor="middle" font-size="10.6" font-weight="800" fill="var(--teal)">Heap 實例區</text>
  <text x="723" y="192" text-anchor="middle" font-size="9.8" fill="var(--ink)">new 建立的獨立物件</text>
  <text x="723" y="209" text-anchor="middle" font-size="9.5" fill="var(--amber)">各自擁有欄位互不干擾</text>
</svg>'''


def svg_six_step_wizard(doc_mode, classes, day_num):
    """Step 01：6 步零失誤操作路徑圖 SVG（實作模式＝Eclipse 開案 6 步；考題模式＝解題追蹤 6 步）。"""
    proj = f"Day{day_num}Lab"
    c1 = classes[0] if classes else "MainApp"
    c2 = classes[1] if len(classes) > 1 else ("AppUI" if doc_mode["id"] == "lab_swing" else "Test")

    if doc_mode["id"] == "oop_exam":
        steps = [
            ("① 先看能不能編譯", "檢查語法、型別與存取修飾詞", "private / static / 檔名一致", "#0369a1", "var(--primary)"),
            ("② 確認多載與 this()", "找出最精準的參數簽名", "留意 this() 必放第一行", "#0f766e", "var(--teal)"),
            ("③ 畫出記憶體三區", "切分 Method Area / Stack / Heap", "static 共用 vs 實例各自獨立", "#0369a1", "var(--primary)"),
            ("④ 追蹤物件初始化", "預設值 → 欄位初值 → 建構式", "千萬別跳過預設值 0 / null", "#b45309", "var(--amber)"),
            ("⑤ 逐行算副作用", "小心 i++ / ++i 與短路 && ||", "break / continue 標記目標", "#0f766e", "var(--teal)"),
            ("⑥ 核對輸出與選項", "比對空格、冒號與換行", "複選題逐一排除不可靠選項", "#15803d", "var(--green)"),
        ]
    else:
        steps = [
            ("① 建立 Java Project", "File → New → Java Project", f"名：{proj}（不勾 module-info）", "#0369a1", "var(--primary)"),
            ("② 設定編碼 UTF-8", "右鍵專案 → Properties → Resource", "Text file encoding 選 UTF-8", "#0f766e", "var(--teal)"),
            ("③ 建立 Package：com", "右鍵 src → New → Package", "Name 輸入小寫：com → Finish", "#0369a1", "var(--primary)"),
            (f"④ 建立類別：{c1[:12]}", "右鍵 com → New → Class", f"撰寫核心欄位與方法 ({c1})", "#b45309", "var(--amber)"),
            (f"⑤ 入口／介面：{c2[:11]}", "建立含 main 類別或 JFrame", "串接核心邏輯並測試輸入輸出", "#0f766e", "var(--teal)"),
            ("⑥ 確認零紅字執行", "Ctrl+S 存檔 → Ctrl+F11 執行", f"src/com/{c1}.java 編譯通過", "#15803d", "var(--green)"),
        ]

    nodes = []
    coords = [(12, 12), (286, 12), (560, 12), (12, 112), (286, 112), (560, 112)]
    for idx, ((x, y), (t1, t2, t3, stroke, fill_txt)) in enumerate(zip(coords, steps)):
        nodes.append(
            f'<rect x="{x}" y="{y}" width="246" height="74" rx="10" fill="{stroke}" fill-opacity="0.10" stroke="{stroke}" stroke-width="1.5"/>'
            f'<text x="{x + 12}" y="{y + 21}" font-size="11.8" font-weight="800" fill="{fill_txt}">{_esc(t1)}</text>'
            f'<text x="{x + 12}" y="{y + 40}" font-size="10.6" fill="var(--ink)">{_esc(t2)}</text>'
            f'<text x="{x + 12}" y="{y + 58}" font-size="10.2" font-weight="700" fill="{fill_txt}">{_esc(t3)}</text>'
        )
    arrows = (
        '<line x1="260" y1="49" x2="282" y2="49" stroke="#0369a1" stroke-width="2" marker-end="url(#w6a)"/>'
        '<line x1="534" y1="49" x2="556" y2="49" stroke="#0369a1" stroke-width="2" marker-end="url(#w6a)"/>'
        '<path d="M 683 88 L 683 98 L 135 98 L 135 108" fill="none" stroke="#0369a1" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#w6a)"/>'
        '<line x1="260" y1="149" x2="282" y2="149" stroke="#0369a1" stroke-width="2" marker-end="url(#w6a)"/>'
        '<line x1="534" y1="149" x2="556" y2="149" stroke="#0369a1" stroke-width="2" marker-end="url(#w6a)"/>'
    )
    return f'''<svg class="diag-svg" viewBox="0 0 820 198" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="6 步驟視覺流程圖">
  <defs><marker id="w6a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0369a1"/></marker></defs>
  {"".join(nodes)}{arrows}
</svg>'''


def svg_concept_flow(steps_list, marker_id: str):
    """將知識庫 flow 或程式邏輯管線繪製為精準橫向 4 關卡 SVG。"""
    items = [str(x) for x in (steps_list or [])][:4]
    if len(items) < 2:
        items = ["讀取輸入與條件", "執行核心運算", "更新物件或狀態", "輸出與驗收結果"]
    n = len(items)
    gap = 28
    pad = 14
    w = (820 - pad * 2 - gap * (n - 1)) // n
    palette = [
        ("#0369a1", "var(--primary)"),
        ("#0f766e", "var(--teal)"),
        ("#b45309", "var(--amber)"),
        ("#15803d", "var(--green)"),
    ]
    parts = []
    for i, label in enumerate(items):
        x = pad + i * (w + gap)
        stroke, txt_col = palette[i % len(palette)]
        parts.append(
            f'<rect x="{x}" y="16" width="{w}" height="74" rx="10" fill="{stroke}" fill-opacity="0.11" stroke="{stroke}" stroke-width="1.5"/>'
            f'<text x="{x + w // 2}" y="38" text-anchor="middle" font-size="11.2" font-weight="800" fill="{txt_col}">關卡 {i + 1}</text>'
            f'<text x="{x + w // 2}" y="62" text-anchor="middle" font-size="10.8" font-weight="700" fill="var(--ink)">{_esc(_trim(label, 18))}</text>'
        )
        if i < n - 1:
            ax1 = x + w + 2
            ax2 = x + w + gap - 4
            parts.append(
                f'<line x1="{ax1}" y1="53" x2="{ax2}" y2="53" stroke="#0369a1" stroke-width="2" marker-end="url(#{marker_id})"/>'
            )
    return f'''<svg class="diag-svg" viewBox="0 0 820 106" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="程式核心執行管線圖">
  <defs><marker id="{marker_id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0369a1"/></marker></defs>
  {"".join(parts)}
</svg>'''


def svg_memory_vs_concept(has_static: bool, has_encap: bool):
    """Step 02 左/右兩張新手生活類比 SVG（Instance vs Static 與 Stack vs Heap / 封裝閘門）。"""
    left_svg = '''<svg class="diag-svg" viewBox="0 0 460 184" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="類別共用區與物件實例獨立區對照圖">
  <rect x="44" y="10" width="372" height="56" rx="10" fill="#b45309" fill-opacity="0.14" stroke="#b45309" stroke-width="1.7"/>
  <text x="230" y="30" text-anchor="middle" font-size="11.4" font-weight="800" fill="var(--amber)">🪧 全場唯一共用看板（Method Area · static）</text>
  <text x="230" y="50" text-anchor="middle" font-family="var(--font-mono)" font-size="10.4" font-weight="700" fill="var(--ink)">類別載入即存在 · 所有實例讀寫同一份資料</text>
  <line x1="140" y1="66" x2="86" y2="100" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3"/>
  <line x1="230" y1="66" x2="230" y2="100" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3"/>
  <line x1="320" y1="66" x2="374" y2="100" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3"/>
  <rect x="14" y="102" width="134" height="70" rx="9" fill="#0369a1" fill-opacity="0.10" stroke="#0369a1" stroke-width="1.5"/>
  <text x="81" y="122" text-anchor="middle" font-size="11" font-weight="800" fill="var(--primary)">📦 物件實例 #1</text>
  <text x="81" y="142" text-anchor="middle" font-size="10" fill="var(--ink)">獨立實例欄位</text>
  <text x="81" y="159" text-anchor="middle" font-size="9.6" fill="var(--green)" font-weight="700">互不覆蓋！</text>
  <rect x="163" y="102" width="134" height="70" rx="9" fill="#0369a1" fill-opacity="0.10" stroke="#0369a1" stroke-width="1.5"/>
  <text x="230" y="122" text-anchor="middle" font-size="11" font-weight="800" fill="var(--primary)">📦 物件實例 #2</text>
  <text x="230" y="142" text-anchor="middle" font-size="10" fill="var(--ink)">獨立實例欄位</text>
  <text x="230" y="159" text-anchor="middle" font-size="9.6" fill="var(--green)" font-weight="700">互不覆蓋！</text>
  <rect x="312" y="102" width="134" height="70" rx="9" fill="#0f766e" fill-opacity="0.10" stroke="#0f766e" stroke-width="1.5"/>
  <text x="379" y="122" text-anchor="middle" font-size="11" font-weight="800" fill="var(--teal)">📦 物件實例 #3</text>
  <text x="379" y="142" text-anchor="middle" font-size="10" fill="var(--ink)">new 一次多一張</text>
  <text x="379" y="159" text-anchor="middle" font-size="9.6" fill="var(--amber)" font-weight="700">清除參考不影響 static</text>
</svg>'''

    if has_encap:
        right_svg = '''<svg class="diag-svg" viewBox="0 0 460 184" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="封裝 Setter 雙重防呆安檢閘門圖">
  <defs><marker id="c2r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0f766e"/></marker></defs>
  <text x="230" y="24" text-anchor="middle" font-size="11.4" font-weight="800" fill="var(--teal)">🛡️ 為什麼欄位要加 private？靠 Setter 把關所有不合法數值！</text>
  <rect x="14" y="46" width="116" height="84" rx="9" fill="#0b1322"/>
  <text x="72" y="78" text-anchor="middle" font-family="var(--font-mono)" font-size="10.8" font-weight="700" fill="#fde68a">obj.setX(v)</text>
  <text x="72" y="102" text-anchor="middle" font-size="10" fill="#94a3b8">外部請求修改</text>
  <line x1="132" y1="88" x2="154" y2="88" stroke="#0f766e" stroke-width="2" marker-end="url(#c2r)"/>
  <rect x="158" y="42" width="136" height="92" rx="10" fill="#b45309" fill-opacity="0.13" stroke="#b45309" stroke-width="1.5"/>
  <text x="226" y="66" text-anchor="middle" font-size="11" font-weight="800" fill="var(--amber)">安檢閘門 if (...)</text>
  <text x="226" y="88" text-anchor="middle" font-size="10" fill="var(--ink)">檢查範圍與狀態</text>
  <text x="226" y="109" text-anchor="middle" font-size="9.8" font-weight="700" fill="var(--red)">不合法 → 直接擋下！</text>
  <line x1="296" y1="88" x2="318" y2="88" stroke="#0f766e" stroke-width="2" marker-end="url(#c2r)"/>
  <rect x="322" y="42" width="124" height="92" rx="10" fill="#15803d" fill-opacity="0.13" stroke="#15803d" stroke-width="1.6"/>
  <text x="384" y="66" text-anchor="middle" font-size="11" font-weight="800" fill="var(--green)">✅ 放行寫入</text>
  <text x="384" y="88" text-anchor="middle" font-family="var(--font-mono)" font-size="10.2" fill="var(--ink)">this.x = v;</text>
  <text x="384" y="109" text-anchor="middle" font-size="9.8" fill="var(--green)">並觸發重算同步</text>
  <text x="230" y="164" text-anchor="middle" font-size="10.4" fill="var(--svg-subtle)">封裝核心口訣：欄位一律 private，讀取用 Getter，修改必經 Setter！</text>
</svg>'''
    else:
        right_svg = '''<svg class="diag-svg" viewBox="0 0 460 184" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Java 編譯與執行管線圖">
  <defs><marker id="c2r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0369a1"/></marker></defs>
  <text x="230" y="24" text-anchor="middle" font-size="11.4" font-weight="800" fill="var(--primary)">⚡ Java 程式從寫完到跑起來的 3 個階段</text>
  <rect x="14" y="46" width="124" height="84" rx="9" fill="#0369a1" fill-opacity="0.10" stroke="#0369a1" stroke-width="1.5"/>
  <text x="76" y="74" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="800" fill="var(--primary)">*.java</text>
  <text x="76" y="96" text-anchor="middle" font-size="10" fill="var(--ink)">人類讀得懂的原始碼</text>
  <text x="76" y="114" text-anchor="middle" font-size="9.5" fill="var(--svg-subtle)">UTF-8 編碼存檔</text>
  <line x1="140" y1="88" x2="164" y2="88" stroke="#0369a1" stroke-width="2" marker-end="url(#c2r)"/>
  <rect x="168" y="46" width="124" height="84" rx="9" fill="#0f766e" fill-opacity="0.10" stroke="#0f766e" stroke-width="1.5"/>
  <text x="230" y="74" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="800" fill="var(--teal)">javac → .class</text>
  <text x="230" y="96" text-anchor="middle" font-size="10" fill="var(--ink)">編譯成 Bytecode</text>
  <text x="230" y="114" text-anchor="middle" font-size="9.5" fill="var(--svg-subtle)">語法錯在此階段報紅</text>
  <line x1="294" y1="88" x2="318" y2="88" stroke="#0369a1" stroke-width="2" marker-end="url(#c2r)"/>
  <rect x="322" y="46" width="124" height="84" rx="9" fill="#15803d" fill-opacity="0.12" stroke="#15803d" stroke-width="1.6"/>
  <text x="384" y="74" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="800" fill="var(--green)">java → JVM</text>
  <text x="384" y="96" text-anchor="middle" font-size="10" fill="var(--ink)">載入並從 main 執行</text>
  <text x="384" y="114" text-anchor="middle" font-size="9.5" fill="var(--green)">一次編譯、到處執行</text>
  <text x="230" y="164" text-anchor="middle" font-size="10.4" fill="var(--svg-subtle)">先分清楚「編譯錯誤（紅字）」與「執行結果不符（邏輯錯）」就能快速除錯！</text>
</svg>'''
    return left_svg, right_svg


# ---------------------------------------------------------------------------
# 6. Smart Step Grouping (Turns any PDF size into crisp 8~14 visual steps)
# ---------------------------------------------------------------------------
def _group_sections_into_steps(sections, kb_topics, max_code_steps: int = 8):
    """將 PDF 章節智慧收斂為適合新手闖關的 Phase B 步驟（維持清晰可讀、不爆頁）。"""
    # Keep sections that have code blocks OR substantial prose/questions
    rich = [s for s in sections if s["codeBlocks"] or s.get("questionNum") or len(s.get("prose", [])) >= 2]
    if not rich:
        rich = sections[:6]

    # If few sections have code blocks, enrich with matched KB runnable examples!
    total_code = sum(len(s["codeBlocks"]) for s in rich)
    if total_code == 0 and kb_topics:
        kb_steps = []
        for t in kb_topics[:5]:
            raw_code = t.get("code", "")
            clean_lines = []
            lbl = []
            for li, ln in enumerate(raw_code.splitlines(), start=1):
                if "//#" in ln:
                    cpart, note_txt = ln.split("//#", 1)
                    clean_lines.append(cpart.rstrip())
                    lbl.append({
                        "line": li, "tag": "觀念詳解",
                        "summary": note_txt.strip()[:44],
                        "detail": note_txt.strip(),
                    })
                else:
                    clean_lines.append(ln)
                    auto = analyze_java_line(ln, li)
                    if auto:
                        lbl.append(auto)
            code_str = "\n".join(clean_lines).strip()
            kb_steps.append({
                "title": t["title"],
                "badge": t.get("en", "Java 21"),
                "intro": t.get("oneLiner", ""),
                "plain": t.get("plain", ""),
                "pro": t.get("pro", [])[:3],
                "flow": t.get("flow", []),
                "pages": "知識庫對應",
                "blocks": [{
                    "id": f"kb_{t['id']}",
                    "title": t.get("codeTitle", "Example.java"),
                    "classes": _extract_class_names(code_str),
                    "code": code_str,
                    "lineCount": len(clean_lines),
                    "concepts": [t["title"]],
                    "lineByLine": lbl,
                    "page": 1,
                }] if code_str else [],
                "choices": [],
                "questionNum": None,
                "prose": [],
            })
        return kb_steps

    # Group rich sections into at most max_code_steps crisp steps
    if len(rich) <= max_code_steps:
        groups = [[s] for s in rich]
    else:
        chunk_size = (len(rich) + max_code_steps - 1) // max_code_steps
        groups = [rich[i:i + chunk_size] for i in range(0, len(rich), chunk_size)]

    steps = []
    for g_idx, grp in enumerate(groups, start=1):
        p_start = grp[0]["pageStart"]
        p_end = grp[-1]["pageStart"]
        page_lbl = f"P.{p_start}" if p_start == p_end else f"P.{p_start}–P.{p_end}"
        blocks = []
        prose = []
        choices = []
        q_nums = []
        for s in grp:
            blocks.extend(s["codeBlocks"])
            if s.get("questionNum") is not None:
                q_nums.append(s["questionNum"])
            if len(grp) == 1:
                choices.extend(s.get("choices", []))
            for pl in s.get("prose", [])[:4]:
                if pl not in prose and len(prose) < 6:
                    prose.append(pl)

        if len(grp) == 1:
            stitle = grp[0]["heading"]
        elif q_nums:
            stitle = f"第 {min(q_nums):02d}–{max(q_nums):02d} 題｜核心程式追蹤與觀念解剖"
        else:
            stitle = f"單元 {g_idx}（{page_lbl}）｜{_trim(grp[0]['heading'], 26)}"

        # Match best KB topic for this group's combined code
        grp_code = "\n".join(b["code"] for b in blocks)
        grp_topics = match_kb_topics("\n".join(prose), grp_code, max_topics=1)
        best_kb = grp_topics[0] if grp_topics else None

        steps.append({
            "title": stitle,
            "badge": page_lbl,
            "intro": best_kb["oneLiner"] if best_kb else f"本步驟涵蓋 {page_lbl}，共收錄 {len(blocks)} 段重點程式與白話逐行解析。",
            "plain": best_kb["plain"] if best_kb else "",
            "pro": best_kb["pro"][:2] if best_kb else [],
            "flow": best_kb.get("flow", []) if best_kb else [],
            "pages": page_lbl,
            "blocks": blocks,
            "choices": choices,
            "questionNum": q_nums[0] if len(q_nums) == 1 else None,
            "prose": prose,
        })
    return steps


# ---------------------------------------------------------------------------
# 7. Interactive Spotlight Code Box HTML Helper
# ---------------------------------------------------------------------------
def _render_spotlight_code_box(block, dom_id: str) -> str:
    lines = block["code"].split("\n")
    lbl_map = {x["line"]: x for x in block.get("lineByLine", [])}
    rows_html = []
    first_note = None
    for i, ln in enumerate(lines, start=1):
        note = lbl_map.get(i)
        if note and first_note is None:
            first_note = note
        has_n = "1" if note else "0"
        tag_attr = _esc(note["tag"]) if note else ""
        sum_attr = _esc(note["summary"]) if note else ""
        det_attr = _esc(note["detail"]) if note else ""
        cls = "code-ln has-note" if note else "code-ln"
        if note and note is first_note:
            cls += " is-cur"
        rows_html.append(
            f'<div class="{cls}" data-ln="{i}" data-has="{has_n}" data-tag="{tag_attr}" '
            f'data-sum="{sum_attr}" data-det="{det_attr}">'
            f'<span class="ln-no">{i}</span>'
            f'<span class="ln-src">{_esc(ln) if ln else " "}</span>'
            f'{("<span class=\"ln-dot\" title=\"點擊看白話詳解\">●</span>" if note else "")}'
            f'</div>'
        )

    init_box = ""
    if first_note:
        init_box = (
            f'<div class="spot-panel" data-spot-panel="{dom_id}">'
            f'<div class="spot-hd">'
            f'<span><span class="badge blue" data-sp-tag>{_esc(first_note["tag"])}</span> '
            f'<strong data-sp-sum>第 {first_note["line"]} 行：{_esc(first_note["summary"])}</strong></span>'
            f'<span style="display:flex;gap:5px;">'
            f'<button type="button" class="btn xs" data-sp-prev="{dom_id}">◀ 上一行</button>'
            f'<button type="button" class="btn xs primary" data-sp-next="{dom_id}">▶ 下一行</button>'
            f'</span></div>'
            f'<p class="spot-det" data-sp-det>{_esc(first_note["detail"])}</p>'
            f'</div>'
        )

    # Expandable full line-by-line table inside accordion for quick print / skim
    table_rows = []
    for n in block.get("lineByLine", []):
        table_rows.append(
            f'<tr><td style="font-family:var(--font-mono);white-space:nowrap;">L{n["line"]}</td>'
            f'<td><span class="badge blue">{_esc(n["tag"])}</span></td>'
            f'<td><strong>{_esc(n["summary"])}</strong><div style="color:var(--muted);font-size:12.2px;">{_esc(n["detail"])}</div></td></tr>'
        )
    all_notes_acc = (
        f'<details class="acc" style="margin-top:8px;">'
        f'<summary>📖 展開全部 {len(table_rows)} 行逐行白話詳解對照表</summary>'
        f'<div class="acc-body"><div class="tbl-wrap"><table>'
        f'<thead><tr><th>行號</th><th>語法分類</th><th>白話逐行詳解</th></tr></thead>'
        f'<tbody>{"".join(table_rows)}</tbody></table></div></div></details>'
    ) if table_rows else ""

    concepts_str = " · ".join(block.get("concepts", [])[:3])
    return (
        f'<div class="code-box" data-spot-box="{dom_id}">'
        f'<div class="code-hd">'
        f'<span>{_esc(block["title"])}（{block["lineCount"]} 行 · {_esc(concepts_str)}）</span>'
        f'<button type="button" class="copy-btn" data-copy="{dom_id}_raw">📋 複製</button>'
        f'</div>'
        f'<div class="code-lines">{"".join(rows_html)}</div>'
        f'<pre id="{dom_id}_raw" hidden>{_esc(block["code"])}</pre>'
        f'{init_box}'
        f'</div>'
        f'{all_notes_acc}'
    )


# ---------------------------------------------------------------------------
# 8. Main Lab 25 Visual Beginner Guide HTML Renderer
# ---------------------------------------------------------------------------
def render_visual_beginner_guide_html(
    title: str,
    source_name: str,
    num_pages: int,
    sections,
    concepts,
    target_day_num: int = 10,
    full_text: str = "",
):
    """產生完整「Lab 25 智慧生成模式：完全步驟 ＋ 新手完全圖解版」單一離線 HTML。"""
    all_blocks = [b for s in sections for b in s.get("codeBlocks", [])]
    all_code = "\n\n".join(b["code"] for b in all_blocks)
    if not full_text:
        full_text = "\n".join(s.get("rawText", "") for s in sections)

    doc_mode = detect_document_mode(full_text, sections, all_code)
    kb_topics = match_kb_topics(full_text, all_code, max_topics=6)
    ans_map = extract_answer_key(full_text)

    classes = []
    for b in all_blocks:
        for c in b.get("classes", []):
            if c not in classes:
                classes.append(c)

    explained_lines = sum(len(b.get("lineByLine", [])) for b in all_blocks)
    stats = {
        "numPages": num_pages,
        "codeCount": len(all_blocks),
        "explainedLines": explained_lines,
        "conceptCount": len(concepts),
    }

    phase_b_steps = _group_sections_into_steps(sections, kb_topics, max_code_steps=8)

    # Build step metadata list for Sidebar Roadmap & JS Progress Tracker
    # Phase A: s00, s01, s02
    # Phase B: s03 .. s(2+M)
    # Phase C: sSim
    # Phase D: sFinal
    roadmap = [
        {"id": "s00", "num": "00", "phase": "A", "label": "30 秒看懂全貌與架構"},
        {"id": "s01", "num": "01", "phase": "A", "label": "開案／解題 6 步精靈"},
        {"id": "s02", "num": "02", "phase": "A", "label": "新手必懂核心觀念圖解"},
    ]
    for i, st in enumerate(phase_b_steps, start=3):
        roadmap.append({
            "id": f"s{i:02d}",
            "num": f"{i:02d}",
            "phase": "B",
            "label": _trim(st["title"], 18),
        })
    sim_num = len(phase_b_steps) + 3
    final_num = sim_num + 1
    sim_id = f"s{sim_num:02d}"
    final_id = f"s{final_num:02d}"
    roadmap.append({"id": sim_id, "num": f"{sim_num:02d}", "phase": "C", "label": "🎮 互動模擬器＋記憶體"})
    roadmap.append({"id": final_id, "num": f"{final_num:02d}", "phase": "D", "label": "測驗、急救箱與完整碼"})

    # Build Sidebar TOC HTML
    phase_titles = {
        "A": "Phase A · 🌱 新手零基礎起步",
        "B": "Phase B · 🧱 逐段實作與逐行解剖",
        "C": "Phase C · 🎮 互動模擬實驗室",
        "D": "Phase D · 🧪 測驗、急救與完整碼",
    }
    toc_parts = []
    last_phase = None
    for item in roadmap:
        if item["phase"] != last_phase:
            toc_parts.append(f'<div class="phase-lbl">{_esc(phase_titles[item["phase"]])}</div>')
            last_phase = item["phase"]
        toc_parts.append(
            f'<a class="toc-item" href="#{item["id"]}" data-step="{item["id"]}">'
            f'<span class="toc-chk" data-chk="{item["id"]}">✓</span>'
            f'<span class="toc-num">{item["num"]}</span>'
            f'<span>{_esc(item["label"])}</span></a>'
        )

    # SVG Count tracker
    svg_count = 0

    # --- STEP 00 ---
    ov_svg = svg_system_overview(doc_mode, classes, concepts, kb_topics, stats)
    svg_count += 1
    four_cards = []
    if kb_topics:
        for i, t in enumerate(kb_topics[:4], start=1):
            four_cards.append(
                f'<div class="mini-card"><h4>{i}. {_esc(_trim(t["title"], 18))}</h4>'
                f'<p>{_esc(_trim(t["oneLiner"], 68))}</p></div>'
            )
    while len(four_cards) < 4:
        defaults = [
            ("步驟導向學習", "照著左側闖關地圖一步一步打勾，隨時保留學習進度。"),
            ("聚光燈逐行詳解", "點選任一行程式碼即可高亮閱讀白話意義與防呆重點。"),
            ("LIVE 記憶體透視", "免開 IDE 即可單步執行，觀察 Stack / Heap / Static 變化。"),
            ("急救箱與完整碼", "彙整新手常見紅字報錯解法與可一鍵複製之完整程式碼。"),
        ]
        h4, p = defaults[len(four_cards)]
        four_cards.append(f'<div class="mini-card"><h4>{_esc(h4)}</h4><p>{_esc(p)}</p></div>')

    # --- STEP 01 ---
    wiz_svg = svg_six_step_wizard(doc_mode, classes, target_day_num)
    svg_count += 1
    if doc_mode["id"] == "oop_exam":
        step01_danger = (
            '<strong>🚨 新手解題第 1 名地雷警報：</strong>看到題目先別急著心算最後一行輸出！'
            '務必先確認「<strong>能不能編譯（語法／存取權限／多載歧義）</strong>」，再分區寫下 '
            '<code class="inl">static</code> 與每個物件自己的欄位初值，才不會掉進 1Z0-830 陷阱！'
        )
        step01_checks = [
            '<strong>檢查 1：</strong>先掃過每支類別的 <code class="inl">private / public / static</code> 修飾詞與建構式名稱。',
            '<strong>檢查 2：</strong>確認是否有 <code class="inl">this(...)</code> 建構式串接，記住它只能寫在第一行。',
            '<strong>檢查 3：</strong>搭配下方 Step ' + f'{sim_num:02d}' + ' 的即時記憶體白板，核對每一行變數變化再看選項。',
        ]
    else:
        step01_danger = (
            '<strong>🚨 新手第 1 名地雷警報：</strong>在 Eclipse 建立 Java Project 時，最下方的 '
            '<code class="inl">Create module-info.java file</code> <strong>請務必取消勾選！</strong>'
            '若誤建了模組檔，引入 Swing (<code class="inl">javax.swing.*</code>) 時會整片紅字；若已誤建直接右鍵刪除即可。'
        )
        cls_hint = "、".join(f'<code class="inl">{_esc(c)}.java</code>' for c in classes[:3]) or '<code class="inl">Main.java</code>'
        step01_checks = [
            f'<strong>檢查 1：</strong>專案編碼已設為 <code class="inl">UTF-8</code>（右鍵專案 → Properties → Resource），防止中文變亂碼。',
            f'<strong>檢查 2：</strong>確認 <code class="inl">src → com</code> 內建立對應類別：{cls_hint}，且沒有 <code class="inl">module-info.java</code>。',
            '<strong>檢查 3：</strong>每寫完一段程式就按 <code class="inl">Ctrl+S</code>（macOS：<code class="inl">⌘S</code>）讓 Eclipse 即時檢查紅字。',
        ]

    # --- STEP 02 ---
    has_static = any("Static" in c for c in concepts) or bool(re.search(r"\bstatic\s+(?!void\s+main\b)", all_code))
    has_encap = any("封裝" in c for c in concepts) or bool(re.search(r"\bprivate\b", all_code))
    left_c_svg, right_c_svg = svg_memory_vs_concept(has_static, has_encap)
    svg_count += 2

    kb_cards_html = []
    for t in kb_topics[:3]:
        pro_lis = "".join(f"<li>{_esc(re.sub(r'\*\*(.+?)\*\*', r'\1', p))}</li>" for p in t.get("pro", [])[:2])
        kb_cards_html.append(
            f'<div class="mini-card">'
            f'<h4>💡 {_esc(t["title"])}</h4>'
            f'<p><strong>白話比喻：</strong>{_esc(t.get("plain", t.get("oneLiner", "")))}</p>'
            f'<ul>{pro_lis}</ul>'
            f'</div>'
        )

    # --- PHASE B STEPS ---
    phase_b_html = []
    for idx, st in enumerate(phase_b_steps, start=3):
        sid = f"s{idx:02d}"
        flow_block = ""
        if st.get("flow"):
            flow_svg = svg_concept_flow(st["flow"], f"flw{idx}")
            svg_count += 1
            flow_block = (
                f'<div class="svg-box">'
                f'<div class="svg-box-hd"><span>⚡ 本步驟核心執行管線圖解</span><span class="badge blue">流程 SVG</span></div>'
                f'{flow_svg}</div>'
            )

        plain_callout = (
            f'<div class="callout"><strong>🧠 新手白話導讀：</strong>{_esc(st["plain"])}</div>'
            if st.get("plain") else ""
        )

        # Prose / question choices block
        prose_html = ""
        if st.get("prose"):
            lis = "".join(f"<li>{_esc(p)}</li>" for p in st["prose"][:6])
            prose_html = f'<div class="mini-card"><h4>📌 原始講義／題幹重點摘錄</h4><ul>{lis}</ul></div>'

        choices_html = ""
        if st.get("choices"):
            c_rows = "".join(
                f'<tr><td style="width:48px;font-weight:800;color:var(--primary);">{_esc(ch["key"])}.</td><td>{_esc(ch["text"])}</td></tr>'
                for ch in st["choices"]
            )
            ans_badge = ""
            if st.get("questionNum") and st["questionNum"] in ans_map:
                ans_badge = (
                    f'<details class="acc" style="margin-top:6px;"><summary>🔑 點擊揭曉第 {st["questionNum"]:02d} 題參考答案</summary>'
                    f'<div class="acc-body"><div class="callout ok">參考答案：<strong>{_esc(ans_map[st["questionNum"]])}</strong></div></div></details>'
                )
            choices_html = (
                f'<div class="tbl-wrap"><table><thead><tr><th>選項</th><th>內容</th></tr></thead>'
                f'<tbody>{c_rows}</tbody></table></div>{ans_badge}'
            )

        # Code blocks with interactive spotlight
        blocks_html = []
        for bi, blk in enumerate(st["blocks"], start=1):
            dom_id = f"{sid}_b{bi}"
            blocks_html.append(_render_spotlight_code_box(blk, dom_id))

        phase_b_html.append(f'''
      <section class="card" id="{sid}">
        <div class="step-hd">
          <div class="step-hd-l">
            <span class="step-pill">Step {idx:02d}</span>
            <h2>{_esc(st["title"])}</h2>
          </div>
          <button type="button" class="step-done-btn" data-toggle-done="{sid}">☐ 標記完成</button>
        </div>
        <p style="margin:0;">{_esc(st["intro"])}</p>
        {flow_block}
        {plain_callout}
        {prose_html}
        {"".join(blocks_html)}
        {choices_html}
      </section>''')

    # --- PHASE C: LIVE SIMULATOR & MEMORY WHITEBOARD ---
    sim_programs = []
    source_blocks_for_sim = all_blocks[:12]
    if not source_blocks_for_sim:
        for st in phase_b_steps:
            source_blocks_for_sim.extend(st["blocks"])
    for bi, blk in enumerate(source_blocks_for_sim[:12], start=1):
        prog = build_trace_program(f"prog_{bi}", blk["title"], blk["code"])
        if prog["frames"]:
            sim_programs.append(prog)
    if not sim_programs:
        fallback_code = (
            "public class Demo {\n"
            "    static int totalCount = 0;\n"
            "    public static void main(String[] args) {\n"
            "        int score = 95;\n"
            "        totalCount++;\n"
            "        System.out.println(\"Java 21 Ready: \" + score);\n"
            "    }\n"
            "}"
        )
        sim_programs.append(build_trace_program("prog_fallback", "Demo.java（示範）", fallback_code))

    sim_opts_html = "".join(
        f'<option value="{i}">{_esc(p["title"])}（{len(p["frames"])} 步）</option>'
        for i, p in enumerate(sim_programs)
    )

    # --- PHASE D: QUIZ, FIRST-AID, FULL CODE APPENDIX ---
    quiz_items = []
    for t in kb_topics:
        for q in t.get("quiz", [])[:1]:
            quiz_items.append({
                "topic": t["title"],
                "q": q["q"],
                "options": q["options"],
                "answer": q["answer"],
                "explain": q["explain"],
            })
        if len(quiz_items) >= 5:
            break

    quiz_html_parts = []
    for qi, q in enumerate(quiz_items):
        opts_btns = "".join(
            f'<button type="button" class="quiz-opt" data-q="{qi}" data-opt="{oi}">'
            f'<span class="q-let">{chr(65 + oi)}</span><span>{_esc(opt)}</span></button>'
            for oi, opt in enumerate(q["options"])
        )
        quiz_html_parts.append(
            f'<div class="mini-card quiz-card" data-qcard="{qi}" data-ans="{q["answer"]}" data-exp="{_esc(q["explain"])}">'
            f'<h4>Q{qi + 1} · {_esc(q["q"])}</h4>'
            f'<div class="quiz-opts">{opts_btns}</div>'
            f'<div class="quiz-fb" id="qfb_{qi}"></div>'
            f'</div>'
        )

    # First-Aid troubleshooting table (combines universal Eclipse/JDK 21 fixes + KB pitfalls)
    first_aid_rows = [
        ("檔名與 public class 名稱不符", "Java 規定 `public class Foo` 必須存成 `Foo.java`（大小寫須完全一致）。"),
        ("引入 Swing 出現無法存取紅字", "檢查是否誤建 `module-info.java`，直接刪掉它或加上 `requires java.desktop;`。"),
        ("視窗或 Console 中文變亂碼", "Eclipse 右鍵專案 → Properties → Resource → 設 `UTF-8`；終端機加 `-encoding UTF-8`。"),
        ("字串或物件用 `==` 比對失效", "物件比較內容一律用 `.equals(...)`；`==` 只比對記憶體位址是否指向同一個物件。"),
    ]
    for t in kb_topics[:4]:
        for pf in t.get("pitfalls", [])[:1]:
            clean_pf = re.sub(r"\*\*(.+?)\*\*", r"\1", pf)
            if "→" in clean_pf:
                sym, fix = clean_pf.split("→", 1)
                first_aid_rows.append((sym.strip()[:42], fix.strip()))
            else:
                first_aid_rows.append((t["title"][:24] + " 常見誤區", clean_pf))

    first_aid_html = "".join(
        f'<tr><td><strong>{_esc(sym)}</strong></td><td>{_esc(fix)}</td></tr>'
        for sym, fix in first_aid_rows[:8]
    )

    # Exam tips table
    exam_rows = []
    for t in kb_topics[:5]:
        for tip in t.get("exam", [])[:1]:
            exam_rows.append(f'<tr><td><strong>{_esc(_trim(t["title"], 22))}</strong></td><td>{_esc(re.sub(r"\*\*(.+?)\*\*", r"\1", tip))}</td></tr>')
    if not exam_rows:
        exam_rows.append('<tr><td><strong>編譯與執行</strong></td><td>確認 `package` → `import` → `class` 順序與 `main` 方法標準簽名。</td></tr>')

    # Full copyable code accordions
    appendix_blocks = all_blocks if all_blocks else [b for st in phase_b_steps for b in st["blocks"]]
    appendix_html = []
    for ai, blk in enumerate(appendix_blocks[:20], start=1):
        cid = f"fullCode_{ai}"
        appendix_html.append(
            f'<details class="acc">'
            f'<summary>📄 展開完整可複製程式碼 #{ai}：{_esc(blk["title"])}（{blk["lineCount"]} 行）</summary>'
            f'<div class="acc-body"><div class="code-box tall">'
            f'<div class="code-hd"><span>{_esc(blk["title"])}</span>'
            f'<button type="button" class="copy-btn" data-copy="{cid}">📋 複製整段程式碼</button></div>'
            f'<pre id="{cid}">{_esc(blk["code"])}</pre></div></div></details>'
        )

    main_class = classes[-1] if classes else "Main"
    compile_files = " ".join(f"{c}.java" for c in classes[:3]) if classes else "Main.java"
    slug_key = re.sub(r"[^A-Za-z0-9_]+", "_", title).strip("_")[:36] or "pdf_guide"

    badges_html = "".join(f'<span class="badge blue">{_esc(c)}</span>' for c in concepts[:6])
    step_ids_json = json.dumps([r["id"] for r in roadmap])
    sim_programs_json = json.dumps(sim_programs, ensure_ascii=False).replace("</", "<\\/")

    html_doc = f'''<!doctype html>
<html lang="zh-Hant" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="description" content="{_esc(title)}｜完全步驟＋新手完全圖解版：零基礎開案指南、核心觀念 SVG 圖解、聚光燈逐行詳解與即時 Stack/Heap/Static 記憶體模擬器。">
<title>{_esc(title)}：完全步驟＋新手完全圖解版｜JAVA共學趣</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml" sizes="any">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Noto+Sans+TC:wght@400;500;600;700;800&display=swap">
<style>
:root {{
  color-scheme: light;
  --bg: #eef3f9;
  --grid-dot: rgba(15, 23, 42, 0.055);
  --surface: rgba(255, 255, 255, 0.92);
  --surface-solid: #ffffff;
  --surface-2: #f4f8fc;
  --border: #d4e0ec;
  --border-strong: #b9cde2;
  --ink: #0f172a;
  --muted: #475569;
  --primary: #0369a1;
  --primary-2: #0284c7;
  --primary-soft: rgba(3, 105, 161, 0.10);
  --teal: #0f766e;
  --teal-soft: rgba(15, 118, 110, 0.11);
  --amber: #b45309;
  --amber-soft: rgba(217, 119, 6, 0.12);
  --red: #dc2626;
  --red-soft: rgba(220, 38, 38, 0.10);
  --green: #15803d;
  --green-soft: rgba(21, 128, 61, 0.11);
  --code-bg: #0b1322;
  --code-ink: #e2e8f0;
  --svg-panel: #f8fbff;
  --svg-card: #ffffff;
  --svg-subtle: #64748b;
  --shadow: 0 8px 28px rgba(15, 23, 42, 0.06);
  --font-sans: "Noto Sans TC", "Microsoft JhengHei", system-ui, -apple-system, sans-serif;
  --font-mono: "JetBrains Mono", Consolas, monospace;
}}

html[data-theme="dark"] {{
  color-scheme: dark;
  --bg: #07101f;
  --grid-dot: rgba(148, 163, 184, 0.08);
  --surface: rgba(14, 24, 42, 0.90);
  --surface-solid: #0f1b30;
  --surface-2: #15233d;
  --border: #233554;
  --border-strong: #324a72;
  --ink: #e6eef8;
  --muted: #94a3b8;
  --primary: #38bdf8;
  --primary-2: #7dd3fc;
  --primary-soft: rgba(56, 189, 248, 0.15);
  --teal: #2dd4bf;
  --teal-soft: rgba(45, 212, 191, 0.15);
  --amber: #fbbf24;
  --amber-soft: rgba(251, 191, 36, 0.15);
  --red: #f87171;
  --red-soft: rgba(248, 113, 113, 0.16);
  --green: #4ade80;
  --green-soft: rgba(74, 222, 128, 0.15);
  --code-bg: #060b16;
  --code-ink: #e2e8f0;
  --svg-panel: #0b162a;
  --svg-card: #12213b;
  --svg-subtle: #94a3b8;
  --shadow: 0 10px 30px rgba(0, 0, 0, 0.36);
}}

*, *::before, *::after {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0;
  font-family: var(--font-sans);
  background-color: var(--bg);
  background-image: radial-gradient(var(--grid-dot) 1px, transparent 1px);
  background-size: 22px 22px;
  color: var(--ink);
  line-height: 1.68;
  overflow-x: hidden;
}}

.topbar {{
  position: sticky; top: 0; z-index: 50;
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  background: var(--surface); border-bottom: 1px solid var(--border);
  padding: 10px 18px;
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
}}
.topbar-left {{ display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1 1 260px; }}
.brand-pill {{
  background: var(--primary); color: #fff; font-weight: 800;
  padding: 5px 11px; border-radius: 9px; font-size: 12.5px; text-decoration: none; white-space: nowrap; flex-shrink: 0;
}}
html[data-theme="dark"] .brand-pill {{ color: #051320; }}
.topbar-title {{ font-weight: 800; font-size: 14.8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.topbar-actions {{ display: flex; gap: 7px; flex-wrap: wrap; align-items: center; }}
.topbar-actions .btn {{ white-space: nowrap; }}

.btn {{
  display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  padding: 6px 12px; border-radius: 9px; border: 1px solid var(--border-strong);
  background: var(--surface-solid); color: var(--ink); cursor: pointer;
  font: inherit; font-size: 12.4px; font-weight: 700; text-decoration: none; white-space: nowrap;
  transition: border-color 140ms, background 140ms, color 140ms, transform 120ms;
}}
.btn:hover {{ border-color: var(--primary); color: var(--primary); }}
.btn:active {{ transform: translateY(1px); }}
.btn.primary {{ background: var(--primary); border-color: var(--primary); color: #fff; }}
html[data-theme="dark"] .btn.primary {{ color: #051320; }}
.btn.teal {{ background: var(--teal); border-color: var(--teal); color: #fff; }}
html[data-theme="dark"] .btn.teal {{ color: #041c1a; }}
.btn.amber {{ background: var(--amber); border-color: var(--amber); color: #fff; }}
html[data-theme="dark"] .btn.amber {{ color: #1c1000; }}
.btn.sm {{ padding: 4px 9px; font-size: 11.8px; border-radius: 7px; }}
.btn.xs {{ padding: 3px 8px; font-size: 11.2px; border-radius: 6px; }}

.layout {{
  max-width: 1460px; margin: 0 auto; padding: 18px 16px 64px;
  display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 18px; align-items: start;
}}
.layout > * {{ min-width: 0; max-width: 100%; }}

.sidebar {{
  position: sticky; top: 64px; max-height: calc(100vh - 82px); overflow-y: auto;
  background: var(--surface); backdrop-filter: blur(12px);
  border: 1px solid var(--border); border-radius: 16px; padding: 14px; box-shadow: var(--shadow);
  display: flex; flex-direction: column; gap: 11px;
}}
.sb-head {{ display: flex; justify-content: space-between; align-items: center; font-weight: 800; font-size: 13.2px; color: var(--primary); }}
.prog-box {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px; padding: 9px 10px; display: flex; flex-direction: column; gap: 5px; }}
.prog-row {{ display: flex; justify-content: space-between; font-size: 12px; font-weight: 700; }}
.prog-track {{ height: 7px; border-radius: 999px; background: var(--border); overflow: hidden; }}
.prog-fill {{ height: 100%; width: 0%; background: linear-gradient(90deg, var(--primary), var(--teal)); border-radius: 999px; transition: width 220ms ease; }}
.phase-lbl {{ font-size: 11px; font-weight: 800; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; margin-top: 6px; padding-left: 4px; }}
.toc-list {{ display: flex; flex-direction: column; gap: 4px; }}
.toc-item {{
  display: flex; align-items: center; gap: 7px; padding: 6px 8px; border-radius: 8px;
  border: 1px solid transparent; text-decoration: none; color: var(--ink); font-size: 12.2px; font-weight: 600;
  transition: background 120ms, border-color 120ms;
}}
.toc-item:hover {{ background: var(--primary-soft); border-color: var(--border-strong); color: var(--primary); }}
.toc-item.is-active {{ background: var(--primary-soft); border-color: var(--primary); color: var(--primary); font-weight: 800; }}
.toc-chk {{
  width: 17px; height: 17px; border-radius: 5px; border: 1.5px solid var(--border-strong);
  display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  font-size: 11px; background: var(--surface-solid); color: transparent; cursor: pointer;
}}
.toc-item.is-done .toc-chk {{ background: var(--green); border-color: var(--green); color: #fff; }}
.toc-num {{ font-family: var(--font-mono); font-size: 11px; font-weight: 800; color: var(--primary); flex-shrink: 0; }}

.main {{ display: flex; flex-direction: column; gap: 18px; }}
.card {{
  background: var(--surface); backdrop-filter: blur(12px);
  border: 1px solid var(--border); border-radius: 18px; padding: 20px 22px; box-shadow: var(--shadow);
  scroll-margin-top: 74px; display: flex; flex-direction: column; gap: 14px;
}}
.hero {{ gap: 13px; }}
.badges {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
.badge {{
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 9px; border-radius: 999px; font-size: 11.6px; font-weight: 700; white-space: nowrap;
}}
.badge.blue {{ background: var(--primary-soft); color: var(--primary); }}
.badge.teal {{ background: var(--teal-soft); color: var(--teal); }}
.badge.amber {{ background: var(--amber-soft); color: var(--amber); }}
.badge.red {{ background: var(--red-soft); color: var(--red); }}
.badge.green {{ background: var(--green-soft); color: var(--green); }}

.hero h1 {{ margin: 0; font-size: 24px; line-height: 1.3; }}
.hero p {{ margin: 0; font-size: 14px; color: var(--muted); }}
.hero-links {{ display: flex; flex-wrap: wrap; gap: 8px; padding-top: 4px; }}

.step-hd {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 11px; }}
.step-hd-l {{ display: flex; align-items: center; gap: 10px; min-width: 0; }}
.step-pill {{
  font-family: var(--font-mono); font-weight: 800; font-size: 13px;
  padding: 5px 10px; border-radius: 9px; background: var(--primary); color: #fff; flex-shrink: 0;
}}
html[data-theme="dark"] .step-pill {{ color: #051320; }}
.step-pill.p-a {{ background: var(--teal); }}
html[data-theme="dark"] .step-pill.p-a {{ color: #041c1a; }}
.step-pill.p-c {{ background: var(--amber); }}
html[data-theme="dark"] .step-pill.p-c {{ color: #1c1000; }}
.step-pill.p-d {{ background: var(--green); }}
html[data-theme="dark"] .step-pill.p-d {{ color: #041c10; }}
.step-hd h2 {{ margin: 0; font-size: 18.2px; line-height: 1.34; }}
.step-done-btn {{
  display: inline-flex; align-items: center; gap: 5px; padding: 5px 10px; border-radius: 8px;
  border: 1.5px solid var(--border-strong); background: var(--surface-solid); color: var(--muted);
  font: inherit; font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap;
}}
.step-done-btn.is-done {{ background: var(--green-soft); border-color: var(--green); color: var(--green); }}

.callout {{
  border-radius: 11px; padding: 11px 14px; font-size: 13.4px; line-height: 1.6;
  border: 1px solid var(--border); border-left: 4px solid var(--primary); background: var(--primary-soft);
}}
.callout.warn {{ border-left-color: var(--amber); background: var(--amber-soft); }}
.callout.danger {{ border-left-color: var(--red); background: var(--red-soft); }}
.callout.ok {{ border-left-color: var(--green); background: var(--green-soft); }}
.callout strong {{ color: var(--ink); }}

.svg-box {{
  background: var(--surface-2); border: 1px solid var(--border-strong); border-radius: 13px; padding: 11px 12px;
  display: flex; flex-direction: column; gap: 8px;
}}
.svg-box-hd {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12.6px; font-weight: 800; color: var(--primary); }}
.diag-svg {{ width: 100%; height: auto; display: block; border-radius: 9px; background: var(--svg-panel); border: 1px solid var(--border); }}

.grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
.grid-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }}
.grid-4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }}
.grid-2 > *, .grid-3 > *, .grid-4 > * {{ min-width: 0; max-width: 100%; }}

.mini-card {{
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px; padding: 12px 13px;
  display: flex; flex-direction: column; gap: 6px;
}}
.mini-card h4 {{ margin: 0; font-size: 13.5px; color: var(--primary); }}
.mini-card p, .mini-card li {{ margin: 0; font-size: 12.8px; color: var(--muted); }}
.mini-card ul {{ margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 4px; }}

/* Spotlight Code Box */
.code-box {{
  background: var(--code-bg); color: var(--code-ink); border: 1px solid #1e2d48;
  border-radius: 12px; overflow: hidden; display: flex; flex-direction: column;
}}
.code-hd {{
  background: rgba(255, 255, 255, 0.04); border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  padding: 7px 12px; display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
}}
.code-hd span {{ font-family: var(--font-mono); font-size: 12px; color: #94a3b8; font-weight: 700; }}
.copy-btn {{
  background: rgba(56, 189, 248, 0.16); color: #bae6fd; border: 1px solid rgba(56, 189, 248, 0.35);
  border-radius: 6px; padding: 3px 9px; font: inherit; font-size: 11.4px; font-weight: 700; cursor: pointer;
}}
.copy-btn:hover {{ background: rgba(56, 189, 248, 0.28); }}
.code-box pre {{
  margin: 0; padding: 12px 14px; overflow-x: auto; font-family: var(--font-mono);
  font-size: 12.5px; line-height: 1.6; tab-size: 4;
}}
.code-box.tall pre {{ max-height: 440px; }}
.code-lines {{
  padding: 8px 0; overflow-x: auto; font-family: var(--font-mono); font-size: 12.6px; line-height: 1.62;
  max-height: 440px; overflow-y: auto;
}}
.code-ln {{
  display: flex; align-items: baseline; gap: 10px; padding: 2px 12px;
  border-left: 3px solid transparent; transition: background 110ms;
}}
.code-ln.has-note {{ cursor: pointer; }}
.code-ln.has-note:hover {{ background: rgba(56, 189, 248, 0.11); }}
.code-ln.is-cur {{ background: rgba(56, 189, 248, 0.20); border-left-color: #38bdf8; }}
.ln-no {{ width: 32px; text-align: right; color: #64748b; user-select: none; flex-shrink: 0; font-size: 11.5px; }}
.ln-src {{ white-space: pre; flex: 1; color: #e2e8f0; }}
.ln-dot {{ color: #38bdf8; font-size: 9px; flex-shrink: 0; }}
.spot-panel {{
  background: var(--surface-solid); color: var(--ink); border-top: 1px solid var(--border);
  padding: 10px 13px; display: flex; flex-direction: column; gap: 6px;
}}
.spot-hd {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; }}
.spot-det {{ margin: 0; font-size: 12.8px; color: var(--muted); line-height: 1.58; }}
code.inl {{
  font-family: var(--font-mono); font-size: 0.9em; background: var(--primary-soft);
  color: var(--primary); padding: 1px 5px; border-radius: 5px; font-weight: 600;
}}

.tbl-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 11px; background: var(--surface-solid); }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
thead th {{ background: var(--surface-2); color: var(--muted); font-weight: 800; white-space: nowrap; }}
tbody tr:last-child td {{ border-bottom: 0; }}

/* Simulator Grid (Lab 25 Step 11 style) */
.sim-grid {{ display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1.15fr); gap: 14px; align-items: start; }}
.sim-grid > * {{ min-width: 0; max-width: 100%; }}
.sim-win {{
  background: var(--surface-solid); border: 1.5px solid var(--border-strong); border-radius: 13px; overflow: hidden;
  display: flex; flex-direction: column;
}}
.sim-titlebar {{
  background: linear-gradient(90deg, var(--primary), var(--teal)); color: #fff;
  padding: 8px 13px; font-weight: 800; font-size: 13px; display: flex; justify-content: space-between; align-items: center;
}}
html[data-theme="dark"] .sim-titlebar {{ color: #041320; }}
.sim-body {{ padding: 13px; display: flex; flex-direction: column; gap: 10px; }}
.sim-ctrl-bar {{ display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }}
.sim-select {{
  flex: 1 1 200px; padding: 6px 9px; border-radius: 8px; border: 1px solid var(--border-strong);
  background: var(--surface-solid); color: var(--ink); font: inherit; font-size: 12.6px; font-weight: 600;
}}
.sim-code-view {{
  background: var(--code-bg); color: var(--code-ink); border-radius: 9px; padding: 8px 0;
  font-family: var(--font-mono); font-size: 12px; max-height: 240px; overflow: auto;
}}
.sim-line {{ display: flex; gap: 8px; padding: 2px 10px; border-left: 3px solid transparent; white-space: pre; }}
.sim-line.active {{ background: rgba(56, 189, 248, 0.24); border-left-color: #38bdf8; color: #fff; font-weight: 700; }}
.sim-out {{
  background: var(--code-bg); color: #86efac; border-radius: 9px; padding: 9px 11px;
  font-family: var(--font-mono); font-size: 12px; line-height: 1.55; white-space: pre-wrap; min-height: 68px;
}}
.sim-log {{
  font-size: 12px; color: var(--muted); background: var(--surface-2); border: 1px solid var(--border);
  border-radius: 9px; padding: 8px 10px; max-height: 120px; overflow-y: auto;
}}

/* Quiz */
.quiz-opts {{ display: flex; flex-direction: column; gap: 6px; margin-top: 4px; }}
.quiz-opt {{
  display: flex; align-items: center; gap: 8px; text-align: left; width: 100%;
  padding: 7px 10px; border-radius: 8px; border: 1px solid var(--border-strong);
  background: var(--surface-solid); color: var(--ink); font: inherit; font-size: 12.6px; cursor: pointer;
}}
.quiz-opt:hover {{ border-color: var(--primary); }}
.quiz-opt.is-ok {{ background: var(--green-soft); border-color: var(--green); color: var(--green); font-weight: 700; }}
.quiz-opt.is-bad {{ background: var(--red-soft); border-color: var(--red); color: var(--red); font-weight: 700; }}
.q-let {{
  width: 22px; height: 22px; border-radius: 6px; background: var(--primary-soft); color: var(--primary);
  display: inline-flex; align-items: center; justify-content: center; font-weight: 800; font-size: 11.5px; flex-shrink: 0;
}}
.quiz-fb {{ font-size: 12.4px; margin-top: 4px; color: var(--muted); }}

.acc {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 11px; padding: 9px 12px; }}
.acc summary {{ cursor: pointer; font-weight: 800; font-size: 13px; color: var(--primary); }}
.acc:not([open]) .acc-body {{ display: none; }}
.acc-body {{ margin-top: 9px; }}

.chk-list {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 7px; }}
.chk-list li {{
  display: flex; align-items: flex-start; gap: 8px; padding: 7px 10px;
  background: var(--surface-solid); border: 1px solid var(--border); border-radius: 9px; font-size: 13px;
}}
.chk-list input[type="checkbox"] {{ margin-top: 4px; accent-color: var(--primary); width: 15px; height: 15px; flex-shrink: 0; }}

@media (max-width: 1120px) {{
  .layout {{ grid-template-columns: 1fr; }}
  .sidebar {{ position: static; max-height: none; }}
  .toc-list {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}
@media (max-width: 900px) {{
  .grid-2, .grid-3, .sim-grid {{ grid-template-columns: 1fr; }}
  .grid-4 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}
@media (max-width: 720px) {{
  .topbar {{ padding: 9px 12px; gap: 8px; }}
  .topbar-left {{ flex: 1 1 100%; }}
  .topbar-title {{ font-size: 13.5px; white-space: normal; }}
  .topbar-actions {{ width: 100%; justify-content: flex-start; }}
  .layout {{ padding: 12px 10px 44px; }}
  .card {{ padding: 15px 14px; border-radius: 14px; scroll-margin-top: 116px; }}
  .hero h1 {{ font-size: 19.5px; }}
  .toc-list {{ grid-template-columns: 1fr; }}
}}
@media print {{
  .topbar, .sidebar, .copy-btn, .step-done-btn, .sim-ctrl-bar {{ display: none !important; }}
  .layout {{ display: block; padding: 0; }}
  .card {{ break-inside: avoid; box-shadow: none; margin-bottom: 14px; }}
}}
</style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <a class="brand-pill" href="/">← JAVA共學趣</a>
      <span class="topbar-title">{_esc(title)}：完全步驟＋新手完全圖解版</span>
    </div>
    <div class="topbar-actions">
      <a class="btn sm" href="#{sim_id}">🎮 互動模擬器</a>
      <a class="btn sm" href="#{final_id}">📋 急救與完整碼</a>
      <button type="button" class="btn sm" id="printBtn">🖨️ 列印</button>
      <button type="button" class="btn sm primary" id="themeBtn">🌙 深色模式</button>
    </div>
  </header>

  <div class="layout">
    <aside class="sidebar" aria-label="新手完全圖解進度導覽">
      <div class="sb-head">
        <span>🧭 新手闖關步驟地圖</span>
        <span id="progCount">0 / {len(roadmap)}</span>
      </div>
      <div class="prog-box">
        <div class="prog-row">
          <span>實作完成進度</span>
          <span id="progPct" style="font-family:var(--font-mono);color:var(--primary);">0%</span>
        </div>
        <div class="prog-track"><div class="prog-fill" id="progFill"></div></div>
      </div>
      <nav class="toc-list" id="tocNav">
        {"".join(toc_parts)}
      </nav>
    </aside>

    <main class="main">
      <!-- HERO -->
      <section class="card hero">
        <div class="badges">
          <span class="badge blue">Day {target_day_num} · 完全步驟＋新手完全圖解版</span>
          <span class="badge teal">{_esc(doc_mode["badge"])}</span>
          <span class="badge amber">📄 {_esc(source_name)}（共 {num_pages} 頁）</span>
          <span class="badge green">🎮 內建瀏覽器即時記憶體模擬器</span>
        </div>
        <h1>{_esc(title)}：完全步驟 ＋ 新手完全圖解版</h1>
        <p>{_esc(doc_mode["subtitle"])} — 由 <strong>JAVA共學趣自動化中心</strong> 智慧解析 PDF 結構（收錄 {len(all_blocks)} 段程式、{explained_lines} 行白話詳解與 {len(kb_topics)} 大 JDK 21 對應觀念），讓零基礎新手照著步驟打勾即可徹底吸收！</p>
        <div class="badges">{badges_html}</div>
        <div class="hero-links">
          <a class="btn primary" href="#{sim_id}">🎮 直接體驗即時記憶體模擬器</a>
          <a class="btn teal" href="#s01">🌱 從 Step 01 新手零失誤指南開始</a>
          <a class="btn" href="#{final_id}">🧪 跳至互動測驗與新手急救箱</a>
        </div>
      </section>

      <!-- STEP 00 -->
      <section class="card" id="s00">
        <div class="step-hd">
          <div class="step-hd-l">
            <span class="step-pill p-a">Step 00</span>
            <h2>30 秒看懂系統全貌：PDF 核心架構與學習路線</h2>
          </div>
          <button type="button" class="step-done-btn" data-toggle-done="s00">☐ 標記完成</button>
        </div>
        <p style="margin:0;">先別急著一行一行死背程式碼！把整份教材拆成「<strong>輸入與結構 → 核心邏輯與觀念 → JVM 記憶體（Method Area / Stack / Heap）</strong>」三區來看，學習速度立刻翻倍。</p>
        <div class="svg-box">
          <div class="svg-box-hd">
            <span>🗺️ 本單元系統分工與 JVM 記憶體全景圖</span>
            <span class="badge blue">架構全景 SVG</span>
          </div>
          {ov_svg}
        </div>
        <div class="grid-4">{"".join(four_cards)}</div>
      </section>

      <!-- STEP 01 -->
      <section class="card" id="s01">
        <div class="step-hd">
          <div class="step-hd-l">
            <span class="step-pill p-a">Step 01</span>
            <h2>{_esc(doc_mode["wizardTitle"])}</h2>
          </div>
          <button type="button" class="step-done-btn" data-toggle-done="s01">☐ 標記完成</button>
        </div>
        <div class="callout danger">{step01_danger}</div>
        <div class="svg-box">
          <div class="svg-box-hd">
            <span>🖱️ 6 步驟零失誤操作路徑圖</span>
            <span class="badge teal">步驟精靈 SVG</span>
          </div>
          {wiz_svg}
        </div>
        <ul class="chk-list">
          {"".join(f'<li><input type="checkbox"><span>{c}</span></li>' for c in step01_checks)}
        </ul>
      </section>

      <!-- STEP 02 -->
      <section class="card" id="s02">
        <div class="step-hd">
          <div class="step-hd-l">
            <span class="step-pill p-a">Step 02</span>
            <h2>🌱 新手必懂核心觀念白話圖解（看懂再寫碼，效率翻倍！）</h2>
          </div>
          <button type="button" class="step-done-btn" data-toggle-done="s02">☐ 標記完成</button>
        </div>
        <div class="grid-2">
          <div class="svg-box">
            <div class="svg-box-hd"><span>① 記憶體觀念：類別共用區（static）vs 物件實例區</span><span class="badge amber">Memory SVG</span></div>
            {left_c_svg}
          </div>
          <div class="svg-box">
            <div class="svg-box-hd"><span>② {"封裝安檢閘門：private + Setter 防呆" if has_encap else "編譯執行管線：.java → .class → JVM"}</span><span class="badge blue">觀念圖解 SVG</span></div>
            {right_c_svg}
          </div>
        </div>
        <div class="grid-3">{"".join(kb_cards_html)}</div>
      </section>

      <!-- PHASE B STEPS -->
      {"".join(phase_b_html)}

      <!-- PHASE C: INTERACTIVE STEP TRACER + LIVE SVG MEMORY WHITEBOARD -->
      <section class="card" id="{sim_id}">
        <div class="step-hd">
          <div class="step-hd-l">
            <span class="step-pill p-c">Step {sim_num:02d}</span>
            <h2>🎮 互動單步模擬器 ＋ 即時 Stack / Heap / Static 記憶體白板</h2>
          </div>
          <button type="button" class="step-done-btn" data-toggle-done="{sim_id}">☐ 標記完成</button>
        </div>
        <p style="margin:0;">免開 Eclipse 就能在瀏覽器裡一步一步單步追蹤本份 PDF 的 Java 程式！切換上方程式片段，按下 <strong>▶ 下一步</strong> 或 <strong>⏩ 自動播放</strong>，同步觀察右側 <strong>LIVE SVG 記憶體白板</strong> 中 Method Area、Stack 指標與 Heap 物件如何即時連動！</p>

        <div class="sim-ctrl-bar">
          <select id="simProgSel" class="sim-select" aria-label="選擇要追蹤的程式片段">{sim_opts_html}</select>
          <button type="button" class="btn sm" id="simPrevBtn">◀ 上一步</button>
          <button type="button" class="btn sm primary" id="simNextBtn">▶ 下一步</button>
          <button type="button" class="btn sm teal" id="simAutoBtn">⏩ 自動播放</button>
          <button type="button" class="btn sm" id="simResetBtn">🔄 重置 JVM</button>
          <span class="badge blue" id="simStepBadge">Step 1 / 1</span>
        </div>

        <div class="sim-grid">
          <div class="sim-win">
            <div class="sim-titlebar">
              <span id="simProgTitle">🖥️ 程式逐行追蹤視窗</span>
              <span style="font-family:var(--font-mono);font-size:11px;">JDK 21 Trace</span>
            </div>
            <div class="sim-body">
              <div class="sim-code-view" id="simCodeView"></div>
              <div class="callout" id="simCurExplain" style="margin:0;padding:8px 11px;font-size:12.6px;"></div>
              <div>
                <div style="font-size:11.5px;font-weight:800;color:var(--muted);margin-bottom:4px;">Console 模擬輸出</div>
                <div class="sim-out" id="simConsole">（尚未有 Console 輸出，請按「▶ 下一步」執行）</div>
              </div>
            </div>
          </div>

          <div class="svg-box">
            <div class="svg-box-hd">
              <span>🧠 LIVE JVM 記憶體即時透視圖（Method Area · Stack · Heap）</span>
              <span class="badge teal" id="simMemBadge">JVM 就緒</span>
            </div>
            <div id="simSvgHost"></div>
            <div class="sim-log" id="simLog">💡 操作紀錄將即時顯示於此，對照每一行 Java 程式碼對記憶體的影響。</div>
          </div>
        </div>
      </section>

      <!-- PHASE D: QUIZ, FIRST-AID & FULL CODE -->
      <section class="card" id="{final_id}">
        <div class="step-hd">
          <div class="step-hd-l">
            <span class="step-pill p-d">Step {final_num:02d}</span>
            <h2>🧪 互動自我檢測、1Z0-830 考點、新手急救箱與完整程式碼</h2>
          </div>
          <button type="button" class="step-done-btn" data-toggle-done="{final_id}">☐ 標記完成</button>
        </div>

        {f'<div class="grid-2">{"".join(quiz_html_parts)}</div>' if quiz_html_parts else ''}

        <div class="grid-2">
          <div>
            <h3 style="margin:0 0 8px;font-size:14.5px;color:var(--primary);">🎯 1Z0-830 認證考點提醒</h3>
            <div class="tbl-wrap">
              <table>
                <thead><tr><th>主題</th><th>必考重點</th></tr></thead>
                <tbody>{"".join(exam_rows)}</tbody>
              </table>
            </div>
          </div>
          <div>
            <h3 style="margin:0 0 8px;font-size:14.5px;color:var(--red);">🚑 新手紅字／邏輯報錯 1 秒急救箱</h3>
            <div class="tbl-wrap">
              <table>
                <thead><tr><th>症狀</th><th>立刻檢查這裡</th></tr></thead>
                <tbody>{first_aid_html}</tbody>
              </table>
            </div>
          </div>
        </div>

        {"".join(appendix_html)}

        <div class="code-box">
          <div class="code-hd"><span>⚡ 終端機編譯與執行參考指令（JDK 21 / UTF-8）</span><button type="button" class="copy-btn" data-copy="cmdRunBox">📋 複製</button></div>
          <pre id="cmdRunBox">mkdir -p bin
javac -encoding UTF-8 -d bin {_esc(compile_files)}
java -cp bin {_esc(main_class)}</pre>
        </div>

        <div class="hero-links" style="border-top:1px solid var(--border);padding-top:12px;">
          <a class="btn primary" href="#s00">↑ 回到 Step 00 頂部</a>
          <a class="btn" href="/">← 回到 JAVA共學趣主頁</a>
        </div>
      </section>
    </main>
  </div>

<script>
(function () {{
  'use strict';

  function esc(s) {{
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }}

  // 1. Theme Toggle + Persistence
  const themeBtn = document.getElementById('themeBtn');
  function applyTheme(t) {{
    document.documentElement.setAttribute('data-theme', t);
    themeBtn.textContent = t === 'dark' ? '☀️ 亮色模式' : '🌙 深色模式';
    try {{ localStorage.setItem('javaings_visual_guide_theme', t); }} catch (_) {{}}
  }}
  themeBtn.addEventListener('click', () => {{
    applyTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  }});
  try {{
    const savedT = localStorage.getItem('javaings_visual_guide_theme');
    if (savedT) applyTheme(savedT);
  }} catch (_) {{}}
  document.getElementById('printBtn').addEventListener('click', () => window.print());

  // 2. Step Progress Tracker
  const STEP_IDS = {step_ids_json};
  const PROG_KEY = 'javaings_pdf_guide_steps_{slug_key}';
  let doneMap = {{}};
  try {{ doneMap = JSON.parse(localStorage.getItem(PROG_KEY) || '{{}}') || {{}}; }} catch (_) {{}}

  function renderProgress() {{
    let cnt = 0;
    STEP_IDS.forEach(id => {{
      const ok = !!doneMap[id];
      if (ok) cnt++;
      const item = document.querySelector(`.toc-item[data-step="${{id}}"]`);
      if (item) item.classList.toggle('is-done', ok);
      const btn = document.querySelector(`[data-toggle-done="${{id}}"]`);
      if (btn) {{
        btn.classList.toggle('is-done', ok);
        btn.textContent = ok ? '✅ 已完成' : '☐ 標記完成';
      }}
    }});
    const pct = Math.round((cnt / STEP_IDS.length) * 100);
    document.getElementById('progCount').textContent = `${{cnt}} / ${{STEP_IDS.length}}`;
    document.getElementById('progPct').textContent = `${{pct}}%`;
    document.getElementById('progFill').style.width = `${{pct}}%`;
  }}

  function toggleStepDone(id) {{
    doneMap[id] = !doneMap[id];
    try {{ localStorage.setItem(PROG_KEY, JSON.stringify(doneMap)); }} catch (_) {{}}
    renderProgress();
  }}

  // 3. Spotlight Code Line Selector
  function activateSpotLine(box, lineEl) {{
    if (!box || !lineEl) return;
    box.querySelectorAll('.code-ln.is-cur').forEach(el => el.classList.remove('is-cur'));
    lineEl.classList.add('is-cur');
    const panel = box.querySelector('.spot-panel');
    if (!panel) return;
    const tagEl = panel.querySelector('[data-sp-tag]');
    const sumEl = panel.querySelector('[data-sp-sum]');
    const detEl = panel.querySelector('[data-sp-det]');
    if (tagEl) tagEl.textContent = lineEl.getAttribute('data-tag') || '詳解';
    if (sumEl) sumEl.textContent = '第 ' + lineEl.getAttribute('data-ln') + ' 行：' + (lineEl.getAttribute('data-sum') || '');
    if (detEl) detEl.textContent = lineEl.getAttribute('data-det') || '';
  }}

  function stepSpotLine(domId, delta) {{
    const box = document.querySelector(`[data-spot-box="${{domId}}"]`);
    if (!box) return;
    const noted = [...box.querySelectorAll('.code-ln.has-note')];
    if (!noted.length) return;
    let idx = noted.findIndex(el => el.classList.contains('is-cur'));
    if (idx < 0) idx = 0;
    const nextIdx = (idx + delta + noted.length) % noted.length;
    activateSpotLine(box, noted[nextIdx]);
    noted[nextIdx].scrollIntoView({{ block: 'nearest' }});
  }}

  document.addEventListener('click', (e) => {{
    const chk = e.target.closest('[data-chk]');
    if (chk) {{
      e.preventDefault();
      e.stopPropagation();
      toggleStepDone(chk.getAttribute('data-chk'));
      return;
    }}
    const dbtn = e.target.closest('[data-toggle-done]');
    if (dbtn) {{
      toggleStepDone(dbtn.getAttribute('data-toggle-done'));
      return;
    }}
    const cbtn = e.target.closest('[data-copy]');
    if (cbtn) {{
      const target = document.getElementById(cbtn.getAttribute('data-copy'));
      if (target && navigator.clipboard) {{
        navigator.clipboard.writeText(target.textContent).then(() => {{
          const old = cbtn.textContent;
          cbtn.textContent = '✓ 已複製';
          setTimeout(() => {{ cbtn.textContent = old; }}, 1400);
        }});
      }}
      return;
    }}
    const spPrev = e.target.closest('[data-sp-prev]');
    if (spPrev) {{ stepSpotLine(spPrev.getAttribute('data-sp-prev'), -1); return; }}
    const spNext = e.target.closest('[data-sp-next]');
    if (spNext) {{ stepSpotLine(spNext.getAttribute('data-sp-next'), 1); return; }}
    const ln = e.target.closest('.code-ln.has-note');
    if (ln) {{
      activateSpotLine(ln.closest('[data-spot-box]'), ln);
      return;
    }}
    const qopt = e.target.closest('.quiz-opt');
    if (qopt) {{
      const qi = qopt.getAttribute('data-q');
      const picked = Number(qopt.getAttribute('data-opt'));
      const card = document.querySelector(`[data-qcard="${{qi}}"]`);
      if (!card) return;
      const ans = Number(card.getAttribute('data-ans'));
      const exp = card.getAttribute('data-exp') || '';
      card.querySelectorAll('.quiz-opt').forEach(b => {{
        const oi = Number(b.getAttribute('data-opt'));
        b.classList.remove('is-ok', 'is-bad');
        if (oi === ans) b.classList.add('is-ok');
        else if (oi === picked) b.classList.add('is-bad');
      }});
      const fb = document.getElementById('qfb_' + qi);
      if (fb) {{
        fb.innerHTML = (picked === ans ? '<strong style="color:var(--green);">✅ 答對了！</strong> ' : '<strong style="color:var(--red);">❌ 再想一下！</strong> ') + esc(exp);
      }}
      return;
    }}
  }});
  renderProgress();

  // ScrollSpy
  if ('IntersectionObserver' in window) {{
    const links = [...document.querySelectorAll('.toc-item')];
    const obs = new IntersectionObserver((entries) => {{
      entries.forEach(en => {{
        if (en.isIntersecting) {{
          links.forEach(a => a.classList.toggle('is-active', a.getAttribute('data-step') === en.target.id));
        }}
      }});
    }}, {{ rootMargin: '-15% 0px -70% 0px' }});
    STEP_IDS.forEach(id => {{ const el = document.getElementById(id); if (el) obs.observe(el); }});
  }}

  // 4. Phase C Live Step Simulator + SVG Memory Whiteboard
  const SIM_PROGRAMS = {sim_programs_json};
  let curProgIdx = 0;
  let curFrameIdx = 0;
  let autoTimer = null;

  function renderMemorySvg(frame) {{
    const W = 540;
    const stackEntries = Object.entries(frame.stack || {{}});
    const heapList = frame.heap || [];
    const staticEntries = Object.entries(frame.static || {{}});
    const bodyRows = Math.max(2, stackEntries.length, heapList.length);
    const bodyH = Math.max(126, 36 + bodyRows * 46);
    const H = 86 + bodyH + 14;

    const staticText = staticEntries.length
      ? staticEntries.map(([k, v]) => `${{k}}=${{v}}`).join('  |  ')
      : '（本段程式目前尚無異動 static 類別欄位）';

    const parts = [
      `<defs><marker id="sim-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0284c7"/></marker></defs>`,
      `<rect x="10" y="10" width="520" height="62" rx="10" fill="#b45309" fill-opacity="0.14" stroke="#b45309" stroke-width="1.6"/>`,
      `<text x="22" y="30" font-size="11.2" font-weight="800" fill="var(--amber)">🏛️ Method Area：類別與 static 共用區</text>`,
      `<text x="22" y="54" font-family="var(--font-mono)" font-size="10.6" font-weight="700" fill="var(--ink)">${{esc(staticText.slice(0, 68))}}</text>`,
      `<rect x="10" y="84" width="214" height="${{bodyH}}" rx="10" fill="#0369a1" fill-opacity="0.07" stroke="var(--border-strong)"/>`,
      `<text x="20" y="104" font-size="11" font-weight="800" fill="var(--primary)">🖥️ Stack（區域變數與參考）</text>`,
      `<rect x="260" y="84" width="270" height="${{bodyH}}" rx="10" fill="#0f766e" fill-opacity="0.07" stroke="var(--border-strong)"/>`,
      `<text x="272" y="104" font-size="11" font-weight="800" fill="var(--teal)">📦 Heap（new 物件實例區）</text>`,
    ];

    const heapYMap = {{}};
    if (!heapList.length) {{
      parts.push(`<text x="395" y="150" text-anchor="middle" font-size="11" fill="var(--svg-subtle)">尚未配置 Heap 物件實例</text>`);
    }} else {{
      heapList.forEach((h, idx) => {{
        const y = 114 + idx * 46;
        heapYMap[h.id] = y + 20;
        parts.push(`<rect x="270" y="${{y}}" width="250" height="40" rx="8" fill="var(--svg-card)" stroke="#0f766e" stroke-width="1.6"/>`);
        parts.push(`<text x="280" y="${{y + 16}}" font-family="var(--font-mono)" font-size="10.4" font-weight="800" fill="var(--teal)">${{esc(h.id)}} ${{esc(h.className)}}</text>`);
        parts.push(`<text x="280" y="${{y + 32}}" font-family="var(--font-mono)" font-size="9.8" fill="var(--ink)">${{esc(String(h.summary || '').slice(0, 32))}}</text>`);
      }});
    }}

    if (!stackEntries.length) {{
      parts.push(`<text x="117" y="150" text-anchor="middle" font-size="11" fill="var(--svg-subtle)">方法執行堆疊待命中</text>`);
    }} else {{
      stackEntries.forEach(([k, info], idx) => {{
        const y = 114 + idx * 46;
        parts.push(`<rect x="20" y="${{y}}" width="194" height="38" rx="7" fill="var(--svg-card)" stroke="#0284c7" stroke-width="1.4"/>`);
        parts.push(`<text x="28" y="${{y + 16}}" font-family="var(--font-mono)" font-size="10.4" font-weight="800" fill="var(--ink)">${{esc(k)}}</text>`);
        parts.push(`<text x="206" y="${{y + 16}}" text-anchor="end" font-family="var(--font-mono)" font-size="10.2" font-weight="800" fill="var(--primary)">${{esc(String(info.val || '').slice(0, 18))}}</text>`);
        parts.push(`<text x="28" y="${{y + 31}}" font-size="9.2" fill="var(--svg-subtle)">${{esc(info.type || '')}}</text>`);
        if (info.ref && heapYMap[info.ref] != null) {{
          const y1 = y + 19;
          const y2 = heapYMap[info.ref];
          parts.push(`<circle cx="214" cy="${{y1}}" r="3.2" fill="#0284c7"/>`);
          parts.push(`<path d="M 217 ${{y1}} C 238 ${{y1}}, 242 ${{y2}}, 267 ${{y2}}" fill="none" stroke="#0284c7" stroke-width="2" marker-end="url(#sim-arr)"/>`);
        }}
      }});
    }}

    document.getElementById('simSvgHost').innerHTML =
      `<svg class="diag-svg" viewBox="0 0 ${{W}} ${{H}}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="即時 JVM 記憶體連線圖">${{parts.join('')}}</svg>`;
  }}

  function renderSim() {{
    const prog = SIM_PROGRAMS[curProgIdx] || SIM_PROGRAMS[0];
    if (!prog || !prog.frames.length) return;
    curFrameIdx = Math.max(0, Math.min(prog.frames.length - 1, curFrameIdx));
    const frame = prog.frames[curFrameIdx];

    document.getElementById('simProgTitle').textContent = '🖥️ ' + prog.title;
    document.getElementById('simStepBadge').textContent = `Step ${{curFrameIdx + 1}} / ${{prog.frames.length}}`;
    document.getElementById('simMemBadge').textContent = `執行第 ${{frame.line}} 行`;

    const codeHost = document.getElementById('simCodeView');
    codeHost.innerHTML = prog.lines.map((ln, idx) => {{
      const lno = idx + 1;
      const cls = lno === frame.line ? 'sim-line active' : 'sim-line';
      return `<div class="${{cls}}"><span class="ln-no">${{lno}}</span><span>${{esc(ln)}}</span></div>`;
    }}).join('');
    const activeLine = codeHost.querySelector('.sim-line.active');
    if (activeLine) activeLine.scrollIntoView({{ block: 'nearest' }});

    document.getElementById('simCurExplain').innerHTML =
      `<span class="badge blue">${{esc(frame.tag)}}</span> <strong>第 ${{frame.line}} 行：${{esc(frame.summary)}}</strong><br><span style="color:var(--muted);">${{esc(frame.detail)}}</span>`;

    document.getElementById('simConsole').textContent =
      frame.console && frame.console.length ? frame.console.join('\\n') : '（本步尚未產生 Console 輸出）';

    const logs = prog.frames.slice(0, curFrameIdx + 1).slice(-6).reverse();
    document.getElementById('simLog').innerHTML =
      logs.map(f => `<div>• <strong>L${{f.line}}</strong> ${{esc(f.event)}}</div>`).join('');

    renderMemorySvg(frame);
  }}

  function stopAuto() {{
    if (autoTimer) {{ clearInterval(autoTimer); autoTimer = null; }}
    document.getElementById('simAutoBtn').textContent = '⏩ 自動播放';
  }}

  document.getElementById('simProgSel').addEventListener('change', (e) => {{
    stopAuto();
    curProgIdx = Number(e.target.value) || 0;
    curFrameIdx = 0;
    renderSim();
  }});
  document.getElementById('simPrevBtn').addEventListener('click', () => {{
    stopAuto();
    if (curFrameIdx > 0) curFrameIdx--;
    renderSim();
  }});
  document.getElementById('simNextBtn').addEventListener('click', () => {{
    stopAuto();
    const prog = SIM_PROGRAMS[curProgIdx];
    if (prog && curFrameIdx < prog.frames.length - 1) curFrameIdx++;
    renderSim();
  }});
  document.getElementById('simResetBtn').addEventListener('click', () => {{
    stopAuto();
    curFrameIdx = 0;
    renderSim();
  }});
  document.getElementById('simAutoBtn').addEventListener('click', () => {{
    if (autoTimer) {{ stopAuto(); return; }}
    document.getElementById('simAutoBtn').textContent = '⏸ 暫停播放';
    autoTimer = setInterval(() => {{
      const prog = SIM_PROGRAMS[curProgIdx];
      if (!prog || curFrameIdx >= prog.frames.length - 1) {{
        stopAuto();
        return;
      }}
      curFrameIdx++;
      renderSim();
    }}, 1100);
  }});

  renderSim();
}})();
</script>
</body>
</html>'''

    meta = {
        "generatorMode": "visual_beginner_guide",
        "docMode": doc_mode["id"],
        "docModeBadge": doc_mode["badge"],
        "stepCount": len(roadmap),
        "svgCount": svg_count + 1,  # +1 live memory whiteboard SVG
        "quizCount": len(quiz_items),
        "kbTopicIds": [t["id"] for t in kb_topics],
        "classes": classes,
    }
    return html_doc, meta


def generate_pdf_visual_guide(pdf_bytes: bytes, source_filename: str, title: str = "", target_day_num: int = 10):
    """完整 PDF → Lab 25 智慧生成模式（完全步驟＋新手完全圖解版）入口函式。"""
    try:
        from pypdf import PdfReader
    except Exception as e:
        raise RuntimeError(f"無法載入 pypdf 模組：{e}") from e

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages_text = [(p.extract_text() or "") for p in reader.pages]
    num_pages = len(pages_text)
    full_text = "\n".join(pages_text)

    sections, concepts, code_count, total_explained = extract_code_blocks_from_text(pages_text)
    clean_title = title.strip() or os.path.splitext(os.path.basename(source_filename))[0]

    html_content, meta = render_visual_beginner_guide_html(
        title=clean_title,
        source_name=os.path.basename(source_filename),
        num_pages=num_pages,
        sections=sections,
        concepts=concepts,
        target_day_num=target_day_num,
        full_text=full_text,
    )
    return {
        "title": clean_title,
        "html": html_content,
        "numPages": num_pages,
        "sections": sections,
        "concepts": concepts,
        "codeCount": code_count,
        "totalExplained": total_explained,
        "meta": meta,
    }


def main():
    import argparse

    ap = argparse.ArgumentParser(description="JAVA共學趣｜PDF → 完全步驟＋新手完全圖解版（Lab 25 智慧生成模式）")
    ap.add_argument("pdf", help="輸入的 .pdf 檔案路徑")
    ap.add_argument("--day", type=int, default=14, help="歸屬 Day 編號（預設 14）")
    ap.add_argument("--title", default="", help="自訂頁面標題")
    ap.add_argument("--out", default="", help="輸出 HTML 路徑（預設與 PDF 同名 _visual_guide.html）")
    args = ap.parse_args()

    if not os.path.isfile(args.pdf):
        print(f"[ERROR] 找不到 PDF 檔案：{args.pdf}", file=sys.stderr)
        sys.exit(2)

    with open(args.pdf, "rb") as f:
        pdf_bytes = f.read()

    res = generate_pdf_visual_guide(pdf_bytes, os.path.basename(args.pdf), title=args.title, target_day_num=args.day)
    out_path = args.out or (os.path.splitext(args.pdf)[0] + "_visual_guide.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(res["html"])

    print(json.dumps({
        "ok": True,
        "out": os.path.abspath(out_path),
        "title": res["title"],
        "numPages": res["numPages"],
        "codeCount": res["codeCount"],
        "totalExplained": res["totalExplained"],
        "meta": res["meta"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
