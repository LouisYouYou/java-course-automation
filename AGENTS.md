---
description: Architecture, cross-platform CLI/server commands, and env hygiene rules for JAVA course automation & offline PPTX/PDF tutorial generator.
---

# JAVA共學趣 Automation Studio (`java-course-automation`) — Project Rules

## Current State & Repo Layout
- **Repo**: `https://github.com/LouisYouYou/java-course-automation`
- **Core Modules**:
  - `pptx_tutorial.py`: Zero-dependency stdlib Python (`zipfile` + `xml.etree`) PPTX parser & interactive mind-map HTML generator.
  - `pdf_visual_guide.py`: Lab 25 Visual Beginner Guide smart PDF generator (`完全步驟＋新手完全圖解版`) with 4-phase progress roadmap, dynamic XML-safe SVGs, interactive spotlight code walkthrough, live Stack/Heap/Static SVG memory whiteboard, 1Z0-830 self-quiz, and beginner first-aid box.
  - `java_teaching_kb.py`: Offline Java 21 teaching knowledge base (24 JDK-21-verified topics, analogies, flows, UML, pitfalls, 1Z0-830 exam tips, quizzes).
  - `portable_server.py`: Local automation web studio (default port `5588`) for diff/sync, PDF/PPTX tutorial generation, `/api/automation/health`, dynamic local-only UI injection (`automation_studio.js`), and pure-Python Vercel REST API deployment.
  - `automation_studio.js`: Local-only Automation Studio web UI served exclusively by `portable_server.py` (never modifies `java-course-portal` or ships to Vercel).
  - `啟動_JAVA共學趣_自動化中心.command` & `packaging/macos/`: macOS click-to-run Terminal launcher and native Swift/AppKit `.app` builder (`packaging/macos/build_macos_app.sh` → `JAVA共學趣自動化中心.app`).
- **Local-only excluded directories**: `runtime/` (Windows embedded Python), `portal/` (local mirror of `java-course-portal`), `logs/`, `*.app/`, `.env.local`.

## Cross-Platform Setup & Commands (macOS & Windows)
1. Install optional PDF dependency (`pypdf`): `pip install -r requirements.txt` (pure PPTX conversion requires zero third-party packages).
2. Copy `.env.local.example` to `.env.local` and configure:
   - `PORTAL_DIR`: path to your cloned `java-course-portal` folder (e.g. `../java-course-portal` on macOS/Windows; auto-discovered if omitted).
   - `CLASSROOM_SOURCE_URL`: optional remote course source server URL.
   - `VERCEL_TOKEN`, `VERCEL_TEAM_ID`, `VERCEL_PROJECT_ID`, `VERCEL_PROD_URL`: optional, only needed for manual REST API deploy.
3. **macOS Click-to-Run**:
   - Build native `.app` bundle (Menu Bar + Dock lifecycle, auto-browser, clean `Cmd+Q` shutdown):
     ```bash
     ./packaging/macos/build_macos_app.sh
     ```
     Then double-click `JAVA共學趣自動化中心.app` (can also be dragged to `/Applications` or Dock).
   - Or double-click `啟動_JAVA共學趣_自動化中心.command` to run in Terminal with live logs.
4. **Run Web Studio via CLI (macOS & Windows)**:
   ```bash
   python3 portable_server.py
   ```
   Open `http://127.0.0.1:5588/#automation`.
5. **Standalone PPTX / PDF CLI**:
   ```bash
   python3 pptx_tutorial.py "slides.pptx" --day 11 --out tutorial.html
   python3 pptx_tutorial.py "slides.pptx" --dump
   python3 pdf_visual_guide.py "lab.pdf" --day 14 --out guide.html
   python3 portable_server.py --build-pdf "lab.pdf" --day=14
   ```

## Security & Sync Guardrails
- **NEVER commit** `.env.local`, `runtime/`, `portal/`, or hardcode Vercel team/project IDs or private LAN IPs into Python source files.
- Keep `java_teaching_kb.py` code examples compilable under JDK 21.
