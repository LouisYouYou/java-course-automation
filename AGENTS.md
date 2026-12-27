---
description: Architecture, cross-platform CLI/server commands, and env hygiene rules for JAVA course automation & offline PPTX/PDF tutorial generator.
---

# JAVA共學趣 Automation Studio (`java-course-automation`) — Project Rules

## Current State & Repo Layout
- **Repo**: `https://github.com/LouisYouYou/java-course-automation`
- **Core Modules**:
  - `pptx_tutorial.py`: Zero-dependency stdlib Python (`zipfile` + `xml.etree`) PPTX parser & interactive mind-map HTML generator.
  - `java_teaching_kb.py`: Offline Java 21 teaching knowledge base (24 JDK-21-verified topics, analogies, flows, UML, pitfalls, 1Z0-830 exam tips, quizzes).
  - `portable_server.py`: Local automation web studio (default port `5588`) for diff/sync, PDF/PPTX tutorial generation, and pure-Python Vercel REST API deployment.
- **Local-only excluded directories**: `runtime/` (Windows embedded Python), `portal/` (local mirror of `java-course-portal`), `.env.local`.

## Cross-Platform Setup & Commands (macOS & Windows)
1. Install optional PDF dependency (`pypdf`): `pip install -r requirements.txt` (pure PPTX conversion requires zero third-party packages).
2. Copy `.env.local.example` to `.env.local` and configure:
   - `PORTAL_DIR`: path to your cloned `java-course-portal` folder (e.g. `../java-course-portal` on macOS/Windows).
   - `CLASSROOM_SOURCE_URL`: optional remote course source server URL.
   - `VERCEL_TOKEN`, `VERCEL_TEAM_ID`, `VERCEL_PROJECT_ID`, `VERCEL_PROD_URL`: optional, only needed for manual REST API deploy.
3. **Run Web Studio (macOS & Windows)**:
   ```bash
   python3 portable_server.py
   ```
   Open `http://127.0.0.1:5588/#automation`.
4. **Standalone PPTX → Interactive Mind-Map HTML CLI**:
   ```bash
   python3 pptx_tutorial.py "slides.pptx" --day 11 --out tutorial.html
   python3 pptx_tutorial.py "slides.pptx" --dump
   ```

## Security & Sync Guardrails
- **NEVER commit** `.env.local`, `runtime/`, `portal/`, or hardcode Vercel team/project IDs or private LAN IPs into Python source files.
- Keep `java_teaching_kb.py` code examples compilable under JDK 21.
