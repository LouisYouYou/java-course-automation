====================================================================
  JAVA共學趣｜自動化同步比對 & PDF／PPTX Java 教學頁產生中心（Portable 可攜版）
====================================================================

【特色】
1. 免安裝 Python、免安裝 Node.js、免 Vercel CLI！
   本資料夾已內建完整可攜式 Python 3.10 + pypdf 引擎，
   直接複製整個資料夾（或解壓縮 .zip）到任何 Windows 10/11 電腦即可使用。
2. 完整保留本地專用管理功能：
   - 🔄 教室伺服器（於 .env.local 設定 CLASSROOM_SOURCE_URL）自動掃描、逐行 Diff 比對與一鍵同步
   - 🗺️ 上傳或挑選本機 .pdf，以「Lab 25 智慧生成模式」自動產出「完全步驟＋新手完全圖解版」互動網頁（含 4 階段闖關地圖、SVG 圖解、聚光燈逐行詳解、即時記憶體模擬器與急救箱）
   - 🧠 上傳或挑選本機 .pptx 自動產生「心智圖 × 深入淺出」Java 教學網頁（完全離線、免 API Key）
   - 📚 管理已產生的教學網頁（預覽、重新註冊、刪除）
   - 🚀 安全推送至 Vercel（自動保留 api/* 雲端後端，並自動排除本機專用自動化腳本）

【使用方式】
- macOS（原生點擊版，推薦）：
  1. 雙擊「JAVA共學趣自動化中心.app」（亦可拖曳至 Dock 或「應用程式」資料夾）。
     ※ 若尚未建置 .app，可在終端機執行 ./packaging/macos/build_macos_app.sh 一鍵產生。
  2. 瀏覽器會自動開啟 http://127.0.0.1:5588/#automation。
  3. 使用完畢請從上方選單列「JAVA自動化」或 Dock 右鍵選擇「結束並停止伺服器」（或按 Cmd+Q），會同步關閉背景伺服器。
- macOS（終端機雙擊版）：
  1. 雙擊「啟動_JAVA共學趣_自動化中心.command」。
  2. 使用完畢在終端機按 Ctrl+C 即可。
- Windows：
  1. 雙擊「啟動_JAVA共學趣_自動化中心.bat」。
  2. 瀏覽器會自動開啟 http://127.0.0.1:5588/#automation。
  3. 使用完畢直接關閉黑色命令提示字元視窗（或按 Ctrl+C）即可。

【選填：啟用一鍵推送至 Vercel 正式站】
1. 將「.env.local.example」複製並重新命名為「.env.local」。
2. 在裡面填入 VERCEL_TOKEN=你的Token（此檔僅供本機讀取，絕對不會被上傳到 Vercel）。
3. 啟動後切到「🚀 推送至 Vercel」分頁即可預覽部署或推送正式站。

【🧠 PPTX → 心智圖 × 深入淺出 Java 教學頁】
1. 切到「🧠 PPTX 心智圖 × 深入淺出教學」分頁，拖曳 .pptx（可同時拖入該單元的 .java／.txt 範例），
   選擇 Day N 後按「上傳 PPTX 並產生教學頁」；或從下拉選單挑選 portal/day*/ 內已同步的簡報。
2. 產生的單一 HTML 頁面（portal/generated/*_tutorial.html）包含：
   - 互動心智圖兩張：「簡報架構」（依字級／縮排還原投影片階層）與「Java 觀念地圖」
     可展開／收合、拖曳、縮放、全螢幕，並可匯出 SVG／PNG
   - 逐頁精講：投影片原文架構＋白話導讀
   - 觀念深潛：白話比喻（淺出）、專業解析（深入）、運作流程、UML、可執行範例逐行解說、常見陷阱、1Z0-830 考點
   - 實作對照：同單元範例程式逐行白話解說（簡報所在資料夾的 .java／.txt 會自動收錄）
   - 自我檢測（作答紀錄存於瀏覽器）、學習路線進度、中英術語表；支援深色／淺色主題與手機版
3. 勾選「自動加入課程導航資源」會把頁面登記到 assets/course-data.js 的對應 Day。
4. 「每日全自動流水線」同步到新的 .pptx 時也會自動產生教學頁。
5. 命令列（不需開啟伺服器）：
     runtime\python\python.exe portable_server.py --build-pptx "簡報.pptx" --day=11
     runtime\python\python.exe portable_server.py --build-pptx "簡報.pptx" --title="自訂標題" --no-course
     runtime\python\python.exe portable_server.py --build-all-pptx
   亦可單獨預覽解析結果：runtime\python\python.exe pptx_tutorial.py 簡報.pptx --dump
6. 觀念解析來自內建離線知識庫 java_teaching_kb.py（24 個 Java 主題，範例皆以 JDK 21 編譯驗證），
   可自行增修主題、關鍵字與題目。
