# JAVA共學趣 Automation Studio (`java-course-automation`)

專為 `java-course-portal` 打造的**離線教學頁自動產生器與同步自動化中心**，純 Python 實作、無需外部 LLM API Key 即可將課程 `.pptx` 與 `.pdf` 自動轉換為互動式「心智圖 × 深入淺出」Java 21 教學網頁。

## 核心模組

| 檔案 | 說明 |
| :--- | :--- |
| `pptx_tutorial.py` | 零外部相依（標準庫 `zipfile` + `xml.etree`），解析投影片架構、表格、SmartArt 與圖片，自動產出互動心智圖、逐頁精講、觀念深潛與測驗 HTML |
| `pdf_visual_guide.py` | **Lab 25 智慧生成頁面模式（完全步驟＋新手完全圖解版）** PDF 教學引擎，取代舊版表格詳解，自動產出 4 階段闖關地圖、多張專屬 SVG、聚光燈逐行詳解、即時 Stack/Heap/Static 記憶體模擬器、1Z0-830 測驗與新手急救箱 |
| `java_teaching_kb.py` | 內建 24 大 Java 離線教學主題知識庫（所有範例皆以 JDK 21 編譯驗證），含白話比喻、專業解析、流程圖、UML、1Z0-830 考點與自我檢測 |
| `portable_server.py` | 本機自動化 Web 伺服器（預設 port `5588`），整合教材差異掃描、逐行 Diff 同步、PDF/PPTX 轉檔、動態注入本機 UI 與純 Python Vercel REST API 安全部署 |
| `automation_studio.js` | 本機專用自動化中心前端介面（由 `portable_server.py` 動態提供，絕不改動 `java-course-portal` 或上傳至 Vercel） |
| `JAVA共學趣自動化中心.app`（`packaging/macos/`） | macOS 原生點擊啟動應用程式（Dock + 頂部選單列控制、自動開瀏覽器、單例防重啟、`⌘Q` 乾淨關閉伺服器），可執行 `./packaging/macos/build_macos_app.sh` 重建 |
| `啟動_JAVA共學趣_自動化中心.command` | macOS 雙擊終端機啟動腳本（自動偵測 `.venv`，顯示即時伺服器日誌） |
| `Start_Automation_Portable.bat` | Windows 一鍵啟動腳本（有 `runtime/python` 時優先使用可攜式環境，否則自動改用系統 Python） |

## 快速開始

### macOS 一鍵點擊啟動
1. **原生應用程式模式（推薦）**：直接雙擊專案內的 **`JAVA共學趣自動化中心.app`**（亦可拖曳至 Dock 或「應用程式」資料夾）；若為新複製的倉庫，先執行 `./packaging/macos/build_macos_app.sh` 即可自動編譯簽署。
   - 啟動後自動於預設瀏覽器開啟 `http://127.0.0.1:5588/#automation`。
   - 頂部選單列與 Dock 選單支援重新開啟介面、一鍵同步本機課程、檢視日誌與「結束並停止伺服器（`⌘Q`）」。
2. **終端機雙擊模式**：直接雙擊 **`啟動_JAVA共學趣_自動化中心.command`**，可即時查看輸出並以 `Ctrl + C` 停止。

### 命令列與 Windows 啟動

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
