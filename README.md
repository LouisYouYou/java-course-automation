# JAVA共學趣 Automation Studio (`java-course-automation`)

專為 `java-course-portal` 打造的**離線教學頁自動產生器與同步自動化中心**，純 Python 實作、無需外部 LLM API Key 即可將課程 `.pptx` 與 `.pdf` 自動轉換為互動式「心智圖 × 深入淺出」Java 21 教學網頁。

## 核心模組

| 檔案 | 說明 |
| :--- | :--- |
| `pptx_tutorial.py` | 零外部相依（標準庫 `zipfile` + `xml.etree`），解析投影片架構、表格、SmartArt 與圖片，自動產出互動心智圖、逐頁精講、觀念深潛與測驗 HTML |
| `java_teaching_kb.py` | 內建 24 大 Java 離線教學主題知識庫（所有範例皆以 JDK 21 編譯驗證），含白話比喻、專業解析、流程圖、UML、1Z0-830 考點與自我檢測 |
| `portable_server.py` | 本機自動化 Web 伺服器（預設 port `5588`），整合教材差異掃描、逐行 Diff 同步、PDF/PPTX 轉檔與純 Python Vercel REST API 安全部署 |
| `Start_Automation_Portable.bat` | Windows 一鍵啟動腳本（有 `runtime/python` 時優先使用可攜式環境，否則自動改用系統 Python） |

## 快速開始

1. 安裝相依套件（若使用本機 Python；僅解析 PDF 需 `pypdf`，純轉 PPTX 免安裝）：
   ```powershell
   pip install -r requirements.txt
   ```
2. 複製環境範本並依需求設定：
   ```powershell
   copy .env.local.example .env.local
   ```
   - `PORTAL_DIR`：指向本機 `java-course-portal` 目錄（預設 `./portal`）
   - `CLASSROOM_SOURCE_URL`：選填，教室教材來源網址
   - `VERCEL_TOKEN` / `VERCEL_TEAM_ID` / `VERCEL_PROJECT_ID`：選填，僅啟用一鍵 Vercel 部署時需要
3. 啟動本機伺服器或直接命令列轉檔：
   ```powershell
   # 啟動 Web 管理介面（http://127.0.0.1:5588/#automation）
   python portable_server.py

   # 單獨將 PPTX 轉為互動心智圖教學頁（零外部相依）
   python pptx_tutorial.py "簡報.pptx" --day 11 --out tutorial.html
   ```

## 安全與隱私說明

- `.env.local`（個人 Token／Vercel Project ID）、本機內嵌 `runtime/` 與課程網站同步複本 `portal/` 均已由 `.gitignore` 排除，不會提交至版本控制。
