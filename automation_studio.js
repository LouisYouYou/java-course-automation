/* ==========================================================================
   JAVA共學趣｜本機自動化中心前端模組 (served exclusively by portable_server.py)
   - 由 portable_server.py 於本機動態注入，絕不修改或部署至 java-course-portal 正式站
   - 視覺語言對齊 JAVA共學趣 Optical Frosted Glass Engineering System（淺色 / 深色自適應）
   ========================================================================== */
(function () {
  'use strict';

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatBytes(n) {
    const num = Number(n || 0);
    if (!num) return '0 B';
    if (num < 1024) return num + ' B';
    if (num < 1024 * 1024) return (num / 1024).toFixed(1) + ' KB';
    return (num / (1024 * 1024)).toFixed(2) + ' MB';
  }

  function formatTime(iso) {
    if (!iso) return '—';
    try {
      const d = new Date(iso);
      if (isNaN(d.getTime())) return String(iso);
      return d.toLocaleString('zh-TW', { hour12: false });
    } catch (_) {
      return String(iso);
    }
  }

  function readFileAsBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = () => reject(new Error('讀取檔案失敗：' + file.name));
      reader.readAsDataURL(file);
    });
  }

  async function apiJson(url, opts) {
    const res = await fetch(url, {
      cache: 'no-store',
      ...opts,
      headers: {
        'Content-Type': 'application/json',
        ...(opts && opts.headers ? opts.headers : {}),
      },
    });
    const text = await res.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch (_) {
      throw new Error('伺服器回傳非 JSON（HTTP ' + res.status + '）');
    }
    if (!res.ok || data.ok === false) {
      throw new Error(data.error || '請求失敗（HTTP ' + res.status + '）');
    }
    return data;
  }

  function injectStyles() {
    if (document.getElementById('jca-studio-styles')) return;
    const style = document.createElement('style');
    style.id = 'jca-studio-styles';
    style.textContent = `
      .jca-wrap { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
      .jca-hero {
        background: var(--surface-strong);
        border: 1px solid var(--line);
        border-radius: var(--radius);
        padding: 20px 22px;
        box-shadow: var(--shadow), var(--glass-edge);
        backdrop-filter: var(--glass-blur);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: flex-start;
        gap: 16px;
      }
      .jca-hero h2 { margin: 6px 0 6px; font-size: 22px; letter-spacing: -0.01em; }
      .jca-hero p { margin: 0; color: var(--muted); font-size: 13.5px; line-height: 1.6; }
      .jca-pills { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
      .jca-pill {
        display: inline-flex; align-items: center; gap: 6px;
        padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;
        border: 1px solid var(--line); background: var(--surface-2); color: var(--ink);
      }
      .jca-pill.ok { border-color: rgba(5, 150, 105, 0.35); background: var(--teal-soft); color: var(--teal); }
      .jca-pill.warn { border-color: rgba(180, 83, 9, 0.35); background: var(--amber-soft); color: var(--amber); }
      .jca-tabs {
        display: flex; flex-wrap: wrap; gap: 8px;
        padding: 6px; border-radius: var(--radius);
        background: var(--surface); border: 1px solid var(--line);
        backdrop-filter: var(--glass-blur);
      }
      .jca-tab {
        appearance: none; border: 1px solid transparent; background: transparent;
        color: var(--muted); font-family: inherit; font-size: 13.5px; font-weight: 600;
        padding: 9px 14px; border-radius: var(--radius-sm); cursor: pointer;
        transition: all 140ms ease; display: inline-flex; align-items: center; gap: 6px;
      }
      .jca-tab:hover { color: var(--ink); background: var(--surface-2); }
      .jca-tab.active {
        color: #fff; background: var(--primary); border-color: var(--primary);
        box-shadow: 0 4px 12px -4px rgba(3, 105, 161, 0.45);
      }
      .jca-card {
        background: var(--surface-strong);
        border: 1px solid var(--line);
        border-radius: var(--radius);
        padding: 18px 20px;
        box-shadow: var(--shadow), var(--glass-edge);
        backdrop-filter: var(--glass-blur);
        min-width: 0;
      }
      .jca-card h3 { margin: 0 0 8px; font-size: 16px; display: flex; align-items: center; gap: 8px; }
      .jca-card-sub { margin: 0 0 14px; color: var(--muted); font-size: 13px; line-height: 1.6; }
      .jca-grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
      .jca-field { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; }
      .jca-field label { font-size: 12.5px; font-weight: 600; color: var(--muted); }
      .jca-input, .jca-select {
        width: 100%; box-sizing: border-box; padding: 9px 12px;
        border-radius: var(--radius-sm); border: 1px solid var(--line-strong);
        background: var(--surface); color: var(--ink); font-family: inherit; font-size: 13.5px;
      }
      .jca-input:focus, .jca-select:focus { outline: 2px solid var(--primary); outline-offset: 1px; }
      .jca-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
      .jca-drop {
        border: 2px dashed var(--line-strong); border-radius: var(--radius);
        padding: 20px 16px; text-align: center; background: var(--surface-2);
        cursor: pointer; transition: border-color 140ms ease, background 140ms ease;
        margin-bottom: 12px;
      }
      .jca-drop:hover, .jca-drop.dragover { border-color: var(--primary); background: var(--primary-soft); }
      .jca-drop strong { display: block; font-size: 14px; margin-bottom: 4px; }
      .jca-drop span { font-size: 12.5px; color: var(--muted); }
      .jca-msg {
        padding: 11px 14px; border-radius: var(--radius-sm); font-size: 13px; line-height: 1.55;
        border: 1px solid var(--line); background: var(--surface-2); margin-top: 12px;
        word-break: break-word;
      }
      .jca-msg.ok { border-color: rgba(5, 150, 105, 0.35); background: var(--teal-soft); color: var(--teal); }
      .jca-msg.err { border-color: rgba(185, 28, 28, 0.35); background: var(--red-soft); color: var(--red); }
      .jca-msg.info { border-color: rgba(3, 105, 161, 0.35); background: var(--primary-soft); color: var(--primary); }
      .jca-table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: var(--radius-sm); }
      .jca-table { width: 100%; border-collapse: collapse; font-size: 13px; }
      .jca-table th, .jca-table td {
        padding: 9px 11px; text-align: left; border-bottom: 1px solid var(--line); vertical-align: middle;
      }
      .jca-table th { background: var(--surface-2); font-weight: 600; color: var(--muted); white-space: nowrap; }
      .jca-table tr:last-child td { border-bottom: none; }
      .jca-badge {
        display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11.5px; font-weight: 600;
        background: var(--surface-2); color: var(--muted); border: 1px solid var(--line);
      }
      .jca-badge.new { background: var(--teal-soft); color: var(--teal); border-color: rgba(15,118,110,.3); }
      .jca-badge.modified { background: var(--amber-soft); color: var(--amber); border-color: rgba(180,83,9,.3); }
      .jca-badge.error { background: var(--red-soft); color: var(--red); border-color: rgba(185,28,28,.3); }
      .jca-diff {
        margin-top: 12px; background: var(--code-bg); color: var(--code-ink);
        border-radius: var(--radius-sm); padding: 12px; font-family: var(--font-mono);
        font-size: 12px; max-height: 360px; overflow: auto; line-height: 1.5;
      }
      .jca-diff-add { background: rgba(16, 185, 129, 0.16); color: #6ee7b7; display: block; white-space: pre; }
      .jca-diff-del { background: rgba(239, 68, 68, 0.18); color: #fca5a5; display: block; white-space: pre; }
      .jca-diff-eq { color: #cbd5e1; display: block; white-space: pre; }
      .jca-check { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; cursor: pointer; }
      .jca-mono { font-family: var(--font-mono); font-size: 12px; }
      .jca-nav-entry { margin-top: 6px; }
    `;
    document.head.appendChild(style);
  }

  function ensureSidebarNav() {
    const utility = document.querySelector('.nav-utility');
    if (!utility || document.getElementById('jcaSidebarNavBtn')) return;
    const btn = document.createElement('button');
    btn.id = 'jcaSidebarNavBtn';
    btn.className = 'nav-item jca-nav-entry';
    btn.type = 'button';
    btn.setAttribute('data-nav', 'automation');
    btn.innerHTML = `
      <span class="nav-ico" aria-hidden="true">⚙️</span>
      <div class="nav-item-main">
        <span>自動化中心</span>
        <span class="nav-item-sub">本機同步 · PPTX/PDF · 部署</span>
      </div>
      <span class="nav-pill">LOCAL</span>
    `;
    btn.addEventListener('click', () => {
      location.hash = '#automation';
    });
    utility.appendChild(btn);
  }

  function syncSidebarActive() {
    const btn = document.getElementById('jcaSidebarNavBtn');
    if (!btn) return;
    const active = location.hash === '#automation';
    btn.classList.toggle('active', active);
  }

  const studioState = {
    tab: 'pptx',
    health: null,
    localPptx: [],
    suggestedDay: 14,
    localPdfs: [],
    generated: [],
    deployStatus: null,
    scanResult: null,
    diffResult: null,
    pptxFiles: [],
    pptxCompanions: [],
    pdfFile: null,
    busy: false,
    feedback: null,
  };

  async function refreshAll() {
    const [health, pptx, pdfs, gen, dep] = await Promise.all([
      apiJson('/api/automation/health').catch(() => null),
      apiJson('/api/automation/local-pptx').catch(() => ({ pptx: [], suggestedDay: 14 })),
      apiJson('/api/automation/local-pdfs').catch(() => ({ pdfs: [] })),
      apiJson('/api/automation/generated').catch(() => ({ items: [] })),
      apiJson('/api/automation/deploy/status').catch(() => null),
    ]);
    studioState.health = health;
    studioState.localPptx = pptx.pptx || [];
    studioState.suggestedDay = pptx.suggestedDay || 14;
    studioState.localPdfs = pdfs.pdfs || [];
    studioState.generated = gen.items || [];
    studioState.deployStatus = dep;
  }

  function setFeedback(kind, htmlMsg) {
    studioState.feedback = { kind, htmlMsg };
  }

  function renderFeedback() {
    if (!studioState.feedback) return '';
    return `<div class="jca-msg ${esc(studioState.feedback.kind)}">${studioState.feedback.htmlMsg}</div>`;
  }

  function renderPptxTab() {
    const localOpts = studioState.localPptx.length
      ? studioState.localPptx.map((it) =>
          `<option value="${esc(it.relPath)}">${esc(it.relPath)}（${formatBytes(it.sizeBytes)}${it.dayNum ? ' · Day ' + it.dayNum : ''}）</option>`
        ).join('')
      : '<option value="">目前教材資料夾內尚未掃描到 .pptx 檔案</option>';

    const pickedNames = studioState.pptxFiles.length
      ? '已選擇：' + studioState.pptxFiles.map((f) => f.name).join('、')
      : '點擊或拖曳 .pptx（可同時選取同單元的 .java / .txt 範例程式）';

    return `
      <div class="jca-grid-2">
        <div class="jca-card">
          <h3>🧠 上傳 PPTX 產生互動心智圖教學頁</h3>
          <p class="jca-card-sub">完全離線、零 API Key，結合 24 大 JDK 21 驗證知識庫自動產出互動心智圖、逐頁精講、觀念深潛、流程圖、UML 與自我檢測。</p>
          <div class="jca-drop" id="jcaPptxDrop">
            <strong>拖曳 .pptx / .java / .txt 到此處，或點擊選擇檔案</strong>
            <span>${esc(pickedNames)}</span>
            <input type="file" id="jcaPptxInput" accept=".pptx,.java,.txt" multiple hidden>
          </div>
          <div class="jca-row">
            <div class="jca-field" style="flex:1;min-width:120px;">
              <label for="jcaPptxDay">歸屬天數（Day N）</label>
              <input class="jca-input" id="jcaPptxDay" type="number" min="1" max="99" value="${esc(studioState.suggestedDay)}">
            </div>
            <div class="jca-field" style="flex:2;min-width:180px;">
              <label for="jcaPptxTitle">自訂標題（留空自動由簡報推論）</label>
              <input class="jca-input" id="jcaPptxTitle" type="text" placeholder="例如：Day 14｜集合框架與泛型心智圖">
            </div>
          </div>
          <div class="jca-row" style="justify-content:space-between;margin-top:4px;">
            <label class="jca-check"><input type="checkbox" id="jcaPptxAddCourse" checked> 自動註冊至課程導航（course-data.js）</label>
            <button class="btn primary" id="jcaPptxUploadBtn" type="button" ${studioState.busy ? 'disabled' : ''}>⚡ 上傳並產生心智圖教學頁</button>
          </div>
        </div>

        <div class="jca-card">
          <h3>📂 從本機教材資料夾直接轉換</h3>
          <p class="jca-card-sub">自動掃描教材目錄內既有的 <code>day*/</code> 簡報，轉換時會自動收錄同資料夾的 <code>.java / .txt</code> 範例做實作對照。</p>
          <div class="jca-field">
            <label for="jcaLocalPptxSel">選擇已同步的 .pptx（共 ${studioState.localPptx.length} 份）</label>
            <select class="jca-select" id="jcaLocalPptxSel">${localOpts}</select>
          </div>
          <div class="jca-row">
            <button class="btn primary" id="jcaLocalPptxRunBtn" type="button" ${studioState.busy || !studioState.localPptx.length ? 'disabled' : ''}>▶ 轉換選定簡報</button>
            <button class="btn" id="jcaBatchPptxBtn" type="button" ${studioState.busy || !studioState.localPptx.length ? 'disabled' : ''}>🔁 批次轉換全部 PPTX</button>
          </div>
        </div>
      </div>
    `;
  }

  function renderPdfTab() {
    const pypdfOk = studioState.health ? studioState.health.pypdfAvailable : true;
    const localOpts = studioState.localPdfs.length
      ? studioState.localPdfs.map((it) =>
          `<option value="${esc(it.relPath)}">${esc(it.relPath)}（${formatBytes(it.sizeBytes)}）</option>`
        ).join('')
      : '<option value="">目前教材資料夾內尚未掃描到 .pdf 檔案</option>';

    return `
      ${!pypdfOk ? '<div class="jca-msg err">偵測到目前 Python 環境尚未安裝 <code>pypdf</code>，請執行 <code>.venv/bin/pip install -r requirements.txt</code>。</div>' : ''}
      <div class="jca-grid-2">
        <div class="jca-card">
          <h3>🗺️ 上傳 PDF 智慧生成「完全步驟＋新手完全圖解版」</h3>
          <p class="jca-card-sub">採用 Lab 25 新手完全圖解模式：自動判別教材類型，生成左側闖關進度地圖、Eclipse 6 步精靈、多張專屬 SVG 圖解、點擊式聚光燈逐行詳解、即時 Stack/Heap/Static 記憶體模擬器與新手急救箱。</p>
          <div class="jca-drop" id="jcaPdfDrop">
            <strong>拖曳 .pdf 到此處，或點擊選擇檔案</strong>
            <span>${esc(studioState.pdfFile ? '已選擇：' + studioState.pdfFile.name : '支援 Lab 實作題、Swing 專題、OOP 模擬考題卷／詳解卷與原文講義 PDF')}</span>
            <input type="file" id="jcaPdfInput" accept=".pdf" hidden>
          </div>
          <div class="jca-row">
            <div class="jca-field" style="flex:1;min-width:110px;">
              <label for="jcaPdfDay">歸屬天數（Day N）</label>
              <input class="jca-input" id="jcaPdfDay" type="number" min="1" max="99" value="${esc(studioState.suggestedDay)}">
            </div>
            <div class="jca-field" style="flex:2;min-width:180px;">
              <label for="jcaPdfTitle">自訂教學頁標題（選填）</label>
              <input class="jca-input" id="jcaPdfTitle" type="text" placeholder="留空則使用檔名">
            </div>
          </div>
          <div class="jca-row" style="justify-content:space-between;">
            <label class="jca-check"><input type="checkbox" id="jcaPdfAddCourse" checked> 自動註冊至課程導航</label>
            <button class="btn primary" id="jcaPdfUploadBtn" type="button" ${studioState.busy ? 'disabled' : ''}>⚡ 上傳並智慧生成圖解版</button>
          </div>
        </div>

        <div class="jca-card">
          <h3>📂 將本機既有 PDF 轉為新手完全圖解版</h3>
          <p class="jca-card-sub">從 <code>java-course-portal</code> 資料夾中直接挑選既有 PDF，一鍵套用 Lab 25 智慧生成頁面模式。</p>
          <div class="jca-field">
            <label for="jcaLocalPdfSel">選擇本機 PDF（共 ${studioState.localPdfs.length} 份）</label>
            <select class="jca-select" id="jcaLocalPdfSel">${localOpts}</select>
          </div>
          <div class="jca-row">
            <button class="btn primary" id="jcaLocalPdfRunBtn" type="button" ${studioState.busy || !studioState.localPdfs.length ? 'disabled' : ''}>▶ 智慧生成圖解教學頁</button>
          </div>
        </div>
      </div>
    `;
  }

  function renderSyncTab() {
    const defaultSrc = (studioState.health && studioState.health.classroomSourceUrl) || 'http://127.0.0.1:5500/';
    const scan = studioState.scanResult;
    let tableHtml = '';
    if (scan && Array.isArray(scan.items)) {
      const s = scan.summary || {};
      const rows = scan.items.map((it) => {
        const badgeCls = it.status === 'new' ? 'new' : it.status === 'modified' ? 'modified' : it.status === 'error' ? 'error' : '';
        return `
          <tr>
            <td><input type="checkbox" class="jca-sync-chk" value="${esc(it.relPath)}" ${it.selectable ? 'checked' : 'disabled'}></td>
            <td class="jca-mono">${esc(it.relPath)}</td>
            <td><span class="jca-badge ${badgeCls}">${esc(it.status)}</span></td>
            <td>${esc(it.note || '')}</td>
            <td>${it.remoteSize != null ? formatBytes(it.remoteSize) : '—'}</td>
            <td>${it.canDiff ? `<button class="btn sm" data-jca-diff="${esc(it.relPath)}">Diff</button>` : '—'}</td>
          </tr>
        `;
      }).join('');
      tableHtml = `
        <div class="jca-pills" style="margin:12px 0;">
          <span class="jca-pill">總計 ${s.total || 0}</span>
          <span class="jca-pill ok">新增 ${s.newCount || 0}</span>
          <span class="jca-pill warn">已更新 ${s.modifiedCount || 0}</span>
          <span class="jca-pill">一致 ${s.sameCount || 0}</span>
          <span class="jca-pill">僅本機 ${s.localOnlyCount || 0}</span>
        </div>
        <div class="jca-row" style="margin-bottom:10px;">
          <button class="btn primary" id="jcaSyncSelectedBtn" type="button" ${studioState.busy ? 'disabled' : ''}>⬇️ 同步勾選檔案並更新課程索引</button>
        </div>
        <div class="jca-table-wrap">
          <table class="jca-table">
            <thead><tr><th>選取</th><th>檔案路徑</th><th>狀態</th><th>說明</th><th>遠端大小</th><th>比對</th></tr></thead>
            <tbody>${rows || '<tr><td colspan="6">無掃描項目</td></tr>'}</tbody>
          </table>
        </div>
      `;
    }

    let diffHtml = '';
    if (studioState.diffResult) {
      const d = studioState.diffResult;
      const lines = (d.lines || []).slice(0, 400).map((ln) => {
        const cls = ln.type === 'add' ? 'jca-diff-add' : ln.type === 'del' ? 'jca-diff-del' : 'jca-diff-eq';
        const pfx = ln.type === 'add' ? '+ ' : ln.type === 'del' ? '- ' : '  ';
        return `<span class="${cls}">${esc(pfx + ln.text)}</span>`;
      }).join('');
      diffHtml = `
        <div class="jca-card" style="margin-top:12px;">
          <h3>🔍 逐行 Diff：<code>${esc(d.relPath)}</code>（+${d.added || 0} / -${d.removed || 0}）</h3>
          <div class="jca-diff">${lines}</div>
        </div>
      `;
    }

    return `
      <div class="jca-card">
        <h3>🔄 教室來源掃描、逐行 Diff 同步與每日全自動流水線</h3>
        <p class="jca-card-sub">可先掃描教室伺服器差異並檢視 Diff，或直接執行「僅重掃本機資料夾」同步 <code>assets/course-data.js</code>。</p>
        <div class="jca-row" style="align-items:flex-end;">
          <div class="jca-field" style="flex:1;min-width:240px;margin-bottom:0;">
            <label for="jcaSourceUrl">教室教材來源網址（CLASSROOM_SOURCE_URL）</label>
            <input class="jca-input" id="jcaSourceUrl" type="url" value="${esc(defaultSrc)}">
          </div>
          <button class="btn primary" id="jcaScanBtn" type="button" ${studioState.busy ? 'disabled' : ''}>🔍 掃描遠端差異</button>
          <button class="btn" id="jcaSyncLocalBtn" type="button" ${studioState.busy ? 'disabled' : ''}>🗂️ 同步本機課程資料</button>
          <button class="btn" id="jcaDailyPipelineBtn" type="button" ${studioState.busy ? 'disabled' : ''}>⚡ 執行每日流水線（同步＋轉檔）</button>
        </div>
        ${tableHtml}
      </div>
      ${diffHtml}
    `;
  }

  function renderGeneratedTab() {
    const rows = studioState.generated.map((it) => `
      <tr>
        <td>
          <strong>${esc(it.title || it.slug)}</strong>
          <div class="jca-mono" style="color:var(--muted);margin-top:2px;">${esc(it.relPath || '')}</div>
        </td>
        <td><span class="jca-badge">${esc((it.kind || 'pdf').toUpperCase())}</span></td>
        <td>Day ${esc(it.targetDayNum || '—')}</td>
        <td>${esc(it.numPages || 0)} 頁 · ${formatBytes(it.sizeBytes)}</td>
        <td>${esc(formatTime(it.createdAt))}</td>
        <td style="white-space:nowrap;">
          <a class="btn sm primary" href="${esc(it.url || ('/' + it.relPath))}" target="_blank" rel="noopener">預覽 ↗</a>
          <button class="btn sm" data-jca-del="${esc(it.slug)}" ${studioState.busy ? 'disabled' : ''}>刪除</button>
        </td>
      </tr>
    `).join('');

    return `
      <div class="jca-card">
        <h3>📚 已產生的自動化教學頁面（共 ${studioState.generated.length} 頁）</h3>
        <p class="jca-card-sub">刪除頁面時會同時清理關聯媒體資料夾並移除 <code>assets/course-data.js</code> 中的無效連結。</p>
        <div class="jca-table-wrap">
          <table class="jca-table">
            <thead><tr><th>標題與路徑</th><th>類型</th><th>單元</th><th>規模</th><th>建立時間</th><th>操作</th></tr></thead>
            <tbody>${rows || '<tr><td colspan="6">尚無已產生的自動化頁面</td></tr>'}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  function renderDeployTab() {
    const st = studioState.deployStatus || {};
    const histRows = (st.history || []).map((h) => `
      <tr>
        <td>${esc(formatTime(h.timestamp))}</td>
        <td><span class="jca-badge ${h.ok ? 'new' : 'error'}">${esc(h.mode || 'preview')} · ${h.ok ? '成功' : '失敗'}</span></td>
        <td>${esc(h.reason || '')}</td>
        <td>${h.liveUrl ? `<a href="${esc(h.liveUrl)}" target="_blank" rel="noopener">${esc(h.liveUrl)} ↗</a>` : esc(h.error || '—')}</td>
        <td>${h.durationSec != null ? h.durationSec + 's' : '—'}</td>
      </tr>
    `).join('');

    return `
      <div class="jca-card">
        <h3>🚀 安全推送至 Vercel（純 Python REST API）</h3>
        <p class="jca-card-sub">自動保留 <code>api/*</code> Serverless 雲端後端並排除本機專用自動化模組與機密設定檔。</p>
        <div class="jca-pills" style="margin-bottom:14px;">
          <span class="jca-pill ${st.linked ? 'ok' : 'warn'}">認證：${esc(st.account || '未知')}</span>
          <span class="jca-pill">目標專案：${esc(st.targetProject || 'java-course-portal')}</span>
          <span class="jca-pill ${st.hasApiDir ? 'ok' : 'warn'}">api/ 目錄：${st.hasApiDir ? '完整存在' : '缺失'}</span>
          <span class="jca-pill ${st.hasVercelIgnore ? 'ok' : ''}">.vercelignore：${st.hasVercelIgnore ? '已設定' : '未設定'}</span>
        </div>
        ${st.apiWarning ? `<div class="jca-msg err">${esc(st.apiWarning)}</div>` : ''}
        <div class="jca-row" style="align-items:flex-end;margin-top:10px;">
          <div class="jca-field" style="flex:1;min-width:220px;margin-bottom:0;">
            <label for="jcaDeployReason">本次部署備註</label>
            <input class="jca-input" id="jcaDeployReason" type="text" value="macOS 自動化中心手動部署">
          </div>
          <button class="btn" id="jcaDeployPreviewBtn" type="button" ${studioState.busy || !st.linked ? 'disabled' : ''}>🧪 部署預覽版（Preview）</button>
          <button class="btn primary" id="jcaDeployProdBtn" type="button" ${studioState.busy || !st.linked || !st.hasApiDir ? 'disabled' : ''}>🌐 推送正式站（Production）</button>
        </div>
      </div>

      <div class="jca-card">
        <h3>🕒 最近部署紀錄</h3>
        <div class="jca-table-wrap">
          <table class="jca-table">
            <thead><tr><th>時間</th><th>結果</th><th>備註</th><th>網址 / 訊息</th><th>耗時</th></tr></thead>
            <tbody>${histRows || '<tr><td colspan="5">尚無本機部署紀錄</td></tr>'}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  function renderStudio(root) {
    const h = studioState.health || {};
    const tabs = [
      { id: 'pptx', label: '🧠 PPTX 心智圖教學' },
      { id: 'pdf', label: '🗺️ PDF 完全步驟圖解版' },
      { id: 'sync', label: '🔄 教室掃描與同步' },
      { id: 'generated', label: `📚 已產生頁面 (${studioState.generated.length})` },
      { id: 'deploy', label: '🚀 推送至 Vercel' },
    ];

    let bodyHtml = '';
    if (studioState.tab === 'pptx') bodyHtml = renderPptxTab();
    else if (studioState.tab === 'pdf') bodyHtml = renderPdfTab();
    else if (studioState.tab === 'sync') bodyHtml = renderSyncTab();
    else if (studioState.tab === 'generated') bodyHtml = renderGeneratedTab();
    else if (studioState.tab === 'deploy') bodyHtml = renderDeployTab();

    root.innerHTML = `
      <div class="jca-wrap">
        <div class="jca-hero">
          <div>
            <span class="day-badge">PORTABLE AUTOMATION STUDIO</span>
            <h2>JAVA共學趣｜自動化同步與教材產生中心</h2>
            <p>整合離線 PPTX 心智圖教學頁、PDF 逐行詳解、教室差異 Diff 同步與安全 Vercel 部署。</p>
            <div class="jca-pills">
              <span class="jca-pill ${h.portalExists ? 'ok' : 'warn'}">教材路徑：${esc(h.portalDir || '偵測中...')}</span>
              <span class="jca-pill ${h.pypdfAvailable ? 'ok' : 'warn'}">PDF 引擎：${h.pypdfAvailable ? 'pypdf 就緒' : '未安裝 pypdf'}</span>
              <span class="jca-pill ${h.vercelLinked ? 'ok' : ''}">Vercel：${h.vercelLinked ? '已連結' : '僅本機模式'}</span>
              <span class="jca-pill">PID ${esc(h.pid || '—')}</span>
            </div>
          </div>
          <div class="jca-row">
            <button class="btn sm" id="jcaRefreshBtn" type="button" ${studioState.busy ? 'disabled' : ''}>↻ 重新整理狀態</button>
            <a class="btn sm" href="#overview">返回課程首頁</a>
          </div>
        </div>

        <div class="jca-tabs" role="tablist">
          ${tabs.map((t) =>
            `<button type="button" role="tab" aria-selected="${studioState.tab === t.id}" class="jca-tab ${studioState.tab === t.id ? 'active' : ''}" data-jca-tab="${t.id}">${esc(t.label)}</button>`
          ).join('')}
        </div>

        ${renderFeedback()}
        ${bodyHtml}
      </div>
    `;

    bindEvents(root);
  }

  function bindEvents(root) {
    root.querySelectorAll('[data-jca-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        studioState.tab = btn.getAttribute('data-jca-tab');
        renderStudio(root);
      });
    });

    const refreshBtn = root.querySelector('#jcaRefreshBtn');
    if (refreshBtn) {
      refreshBtn.addEventListener('click', async () => {
        studioState.busy = true;
        renderStudio(root);
        try {
          await refreshAll();
          setFeedback('ok', '已更新本機教材、已產生頁面與 Vercel 狀態。');
        } catch (e) {
          setFeedback('err', '狀態更新失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    // PPTX drop & upload
    const pptxDrop = root.querySelector('#jcaPptxDrop');
    const pptxInput = root.querySelector('#jcaPptxInput');
    if (pptxDrop && pptxInput) {
      const handleFiles = (fileList) => {
        const files = Array.from(fileList || []);
        studioState.pptxFiles = files.filter((f) => f.name.toLowerCase().endsWith('.pptx'));
        studioState.pptxCompanions = files.filter((f) => /\.(java|txt)$/i.test(f.name));
        if (!studioState.pptxFiles.length && files.length) {
          setFeedback('err', '請至少包含一個 <code>.pptx</code> 簡報檔。');
        }
        renderStudio(root);
      };
      pptxDrop.addEventListener('click', () => pptxInput.click());
      pptxInput.addEventListener('change', () => handleFiles(pptxInput.files));
      pptxDrop.addEventListener('dragover', (e) => { e.preventDefault(); pptxDrop.classList.add('dragover'); });
      pptxDrop.addEventListener('dragleave', () => pptxDrop.classList.remove('dragover'));
      pptxDrop.addEventListener('drop', (e) => { e.preventDefault(); pptxDrop.classList.remove('dragover'); handleFiles(e.dataTransfer.files); });
    }

    const pptxUploadBtn = root.querySelector('#jcaPptxUploadBtn');
    if (pptxUploadBtn) {
      pptxUploadBtn.addEventListener('click', async () => {
        if (!studioState.pptxFiles.length) {
          setFeedback('err', '請先選擇或拖曳一個 <code>.pptx</code> 檔案。');
          renderStudio(root);
          return;
        }
        studioState.busy = true;
        setFeedback('info', '⏳ 正在解析投影片並產生互動心智圖教學頁...');
        renderStudio(root);
        try {
          const mainFile = studioState.pptxFiles[0];
          const b64 = await readFileAsBase64(mainFile);
          const companions = [];
          for (const cf of studioState.pptxCompanions) {
            companions.push({ fileName: cf.name, base64: await readFileAsBase64(cf) });
          }
          const day = Number((root.querySelector('#jcaPptxDay') || {}).value || studioState.suggestedDay);
          const title = ((root.querySelector('#jcaPptxTitle') || {}).value || '').trim();
          const addToCourse = Boolean((root.querySelector('#jcaPptxAddCourse') || {}).checked);
          const res = await apiJson('/api/automation/parse-pptx', {
            method: 'POST',
            body: JSON.stringify({
              fileName: mainFile.name,
              base64: b64,
              companions,
              title,
              targetDayNum: day,
              addToCourse,
            }),
          });
          await refreshAll();
          const rec = res.record || {};
          setFeedback('ok', `✅ 已產生 <strong>${esc(rec.title)}</strong>（${rec.numPages || 0} 張投影片、${(rec.concepts || []).length} 個觀念、${rec.quizCount || 0} 題測驗）— <a href="${esc(rec.url)}" target="_blank" rel="noopener">立即預覽 ↗</a>`);
        } catch (e) {
          setFeedback('err', 'PPTX 產生失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    const localPptxBtn = root.querySelector('#jcaLocalPptxRunBtn');
    if (localPptxBtn) {
      localPptxBtn.addEventListener('click', async () => {
        const relPath = (root.querySelector('#jcaLocalPptxSel') || {}).value;
        if (!relPath) return;
        studioState.busy = true;
        setFeedback('info', `⏳ 正在轉換 <code>${esc(relPath)}</code>...`);
        renderStudio(root);
        try {
          const res = await apiJson('/api/automation/parse-pptx', {
            method: 'POST',
            body: JSON.stringify({ relPath, addToCourse: true }),
          });
          await refreshAll();
          const rec = res.record || {};
          setFeedback('ok', `✅ 轉換完成：<strong>${esc(rec.title)}</strong> — <a href="${esc(rec.url)}" target="_blank" rel="noopener">開啟教學頁 ↗</a>`);
        } catch (e) {
          setFeedback('err', '轉換失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    const batchPptxBtn = root.querySelector('#jcaBatchPptxBtn');
    if (batchPptxBtn) {
      batchPptxBtn.addEventListener('click', async () => {
        studioState.busy = true;
        setFeedback('info', '⏳ 正在批次轉換資料夾內所有 .pptx 簡報...');
        renderStudio(root);
        try {
          const res = await apiJson('/api/automation/parse-all-pptx', {
            method: 'POST',
            body: JSON.stringify({ addToCourse: true }),
          });
          await refreshAll();
          const okCnt = (res.records || []).length;
          const errCnt = (res.errors || []).length;
          setFeedback(errCnt ? 'err' : 'ok', `批次轉換完成：成功 ${okCnt} 份${errCnt ? '，失敗 ' + errCnt + ' 份' : ''}。`);
        } catch (e) {
          setFeedback('err', '批次轉換失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    // PDF drop & upload
    const pdfDrop = root.querySelector('#jcaPdfDrop');
    const pdfInput = root.querySelector('#jcaPdfInput');
    if (pdfDrop && pdfInput) {
      const handlePdf = (fileList) => {
        const f = Array.from(fileList || []).find((x) => x.name.toLowerCase().endsWith('.pdf'));
        if (!f) {
          setFeedback('err', '請選擇 <code>.pdf</code> 檔案。');
        } else {
          studioState.pdfFile = f;
        }
        renderStudio(root);
      };
      pdfDrop.addEventListener('click', () => pdfInput.click());
      pdfInput.addEventListener('change', () => handlePdf(pdfInput.files));
      pdfDrop.addEventListener('dragover', (e) => { e.preventDefault(); pdfDrop.classList.add('dragover'); });
      pdfDrop.addEventListener('dragleave', () => pdfDrop.classList.remove('dragover'));
      pdfDrop.addEventListener('drop', (e) => { e.preventDefault(); pdfDrop.classList.remove('dragover'); handlePdf(e.dataTransfer.files); });
    }

    const pdfUploadBtn = root.querySelector('#jcaPdfUploadBtn');
    if (pdfUploadBtn) {
      pdfUploadBtn.addEventListener('click', async () => {
        if (!studioState.pdfFile) {
          setFeedback('err', '請先選擇或拖曳一個 <code>.pdf</code> 檔案。');
          renderStudio(root);
          return;
        }
        studioState.busy = true;
        setFeedback('info', '⏳ 正在解析 PDF 並產生逐行詳解...');
        renderStudio(root);
        try {
          const b64 = await readFileAsBase64(studioState.pdfFile);
          const day = Number((root.querySelector('#jcaPdfDay') || {}).value || studioState.suggestedDay);
          const title = ((root.querySelector('#jcaPdfTitle') || {}).value || '').trim();
          const addToCourse = Boolean((root.querySelector('#jcaPdfAddCourse') || {}).checked);
          const res = await apiJson('/api/automation/parse-pdf', {
            method: 'POST',
            body: JSON.stringify({
              fileName: studioState.pdfFile.name,
              base64: b64,
              title,
              targetDayNum: day,
              addToCourse,
            }),
          });
          await refreshAll();
          const rec = res.record || {};
          setFeedback('ok', `✅ 已智慧生成完全步驟圖解版：<strong>${esc(rec.title)}</strong>（${rec.stepCount || 0} 步、${rec.svgCount || 0} 張 SVG、${rec.codeBlockCount || 0} 段程式、${rec.quizCount || 0} 題測驗）— <a href="${esc(rec.url)}" target="_blank" rel="noopener">立即開啟圖解版 ↗</a>`);
        } catch (e) {
          setFeedback('err', 'PDF 解析失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    const localPdfBtn = root.querySelector('#jcaLocalPdfRunBtn');
    if (localPdfBtn) {
      localPdfBtn.addEventListener('click', async () => {
        const relPath = (root.querySelector('#jcaLocalPdfSel') || {}).value;
        if (!relPath) return;
        studioState.busy = true;
        setFeedback('info', `⏳ 正在解析 <code>${esc(relPath)}</code>...`);
        renderStudio(root);
        try {
          const m = relPath.match(/day(\d+)/i);
          const res = await apiJson('/api/automation/parse-pdf', {
            method: 'POST',
            body: JSON.stringify({ relPath, targetDayNum: m ? Number(m[1]) : studioState.suggestedDay, addToCourse: true }),
          });
          await refreshAll();
          const rec = res.record || {};
          setFeedback('ok', `✅ 已智慧生成完全步驟圖解版：<strong>${esc(rec.title)}</strong>（${rec.stepCount || 0} 步、${rec.svgCount || 0} 張 SVG、${rec.codeBlockCount || 0} 段程式）— <a href="${esc(rec.url)}" target="_blank" rel="noopener">立即開啟圖解版 ↗</a>`);
        } catch (e) {
          setFeedback('err', 'PDF 解析失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    // Classroom Scan / Diff / Sync
    const scanBtn = root.querySelector('#jcaScanBtn');
    if (scanBtn) {
      scanBtn.addEventListener('click', async () => {
        const source = ((root.querySelector('#jcaSourceUrl') || {}).value || '').trim();
        studioState.busy = true;
        studioState.diffResult = null;
        setFeedback('info', `⏳ 正在掃描教室來源 <code>${esc(source)}</code>...`);
        renderStudio(root);
        try {
          studioState.scanResult = await apiJson('/api/automation/scan?source=' + encodeURIComponent(source));
          const s = studioState.scanResult.summary || {};
          setFeedback('ok', `掃描完成：共 ${s.total || 0} 檔（新增 ${s.newCount || 0}、已更新 ${s.modifiedCount || 0}）。`);
        } catch (e) {
          setFeedback('err', '遠端掃描失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    const syncLocalBtn = root.querySelector('#jcaSyncLocalBtn');
    if (syncLocalBtn) {
      syncLocalBtn.addEventListener('click', async () => {
        studioState.busy = true;
        setFeedback('info', '⏳ 正在重新掃描本機教材資料夾並更新 course-data.js...');
        renderStudio(root);
        try {
          const res = await apiJson('/api/automation/sync-local', { method: 'POST', body: '{}' });
          await refreshAll();
          setFeedback('ok', `✅ 本機同步完成：共 ${res.dayCount} 天課程（新增天數 ${res.addedDays}、更新範例 ${res.updatedExamples}、新增資源 ${res.addedResources}）。`);
        } catch (e) {
          setFeedback('err', '本機同步失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    const syncSelectedBtn = root.querySelector('#jcaSyncSelectedBtn');
    if (syncSelectedBtn) {
      syncSelectedBtn.addEventListener('click', async () => {
        const source = ((root.querySelector('#jcaSourceUrl') || {}).value || '').trim();
        const relPaths = Array.from(root.querySelectorAll('.jca-sync-chk:checked')).map((el) => el.value);
        if (!relPaths.length) {
          setFeedback('err', '請至少勾選一個檔案。');
          renderStudio(root);
          return;
        }
        studioState.busy = true;
        setFeedback('info', `⏳ 正在同步 ${relPaths.length} 個檔案...`);
        renderStudio(root);
        try {
          const res = await apiJson('/api/automation/sync', {
            method: 'POST',
            body: JSON.stringify({ source, relPaths }),
          });
          await refreshAll();
          setFeedback('ok', `✅ 已同步 ${(res.synced || []).length} 個檔案並更新課程索引。`);
        } catch (e) {
          setFeedback('err', '同步失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    root.querySelectorAll('[data-jca-diff]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const relPath = btn.getAttribute('data-jca-diff');
        const source = ((root.querySelector('#jcaSourceUrl') || {}).value || '').trim();
        studioState.busy = true;
        renderStudio(root);
        try {
          studioState.diffResult = await apiJson('/api/automation/diff', {
            method: 'POST',
            body: JSON.stringify({ source, relPath }),
          });
        } catch (e) {
          setFeedback('err', '取得 Diff 失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    });

    const dailyBtn = root.querySelector('#jcaDailyPipelineBtn');
    if (dailyBtn) {
      dailyBtn.addEventListener('click', async () => {
        const source = ((root.querySelector('#jcaSourceUrl') || {}).value || '').trim();
        studioState.busy = true;
        setFeedback('info', '⏳ 正在執行每日全自動流水線（掃描、同步、轉檔）...');
        renderStudio(root);
        try {
          const res = await apiJson('/api/automation/daily-pipeline', {
            method: 'POST',
            body: JSON.stringify({ source, parsePdfs: true, parsePptx: true, deployMode: 'none' }),
          });
          await refreshAll();
          setFeedback('ok', `✅ 每日流水線完成：同步 ${res.syncedCount || 0} 檔、自動產生 ${(res.parsedPages || []).length} 份教學頁。`);
        } catch (e) {
          setFeedback('err', '每日流水線失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    }

    // Delete generated page
    root.querySelectorAll('[data-jca-del]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const slug = btn.getAttribute('data-jca-del');
        if (!confirm('確定要刪除此自動化教學頁並移除課程連結？')) return;
        studioState.busy = true;
        renderStudio(root);
        try {
          await apiJson('/api/automation/generated?slug=' + encodeURIComponent(slug), { method: 'DELETE' });
          await refreshAll();
          setFeedback('ok', '已刪除教學頁並清理課程導航資源。');
        } catch (e) {
          setFeedback('err', '刪除失敗：' + esc(e.message));
        } finally {
          studioState.busy = false;
          renderStudio(root);
        }
      });
    });

    // Vercel deploy
    const runDeploy = async (mode) => {
      if (mode === 'prod' && !confirm('確定要將目前教材推送至 Vercel 正式站（Production）？')) return;
      const reason = ((root.querySelector('#jcaDeployReason') || {}).value || 'Portable 手動部署').trim();
      studioState.busy = true;
      setFeedback('info', `⏳ 正在推送至 Vercel（${mode}），請稍候...`);
      renderStudio(root);
      try {
        const res = await apiJson('/api/automation/deploy', {
          method: 'POST',
          body: JSON.stringify({ mode, reason }),
        });
        await refreshAll();
        setFeedback('ok', `✅ 部署成功（${res.durationSec}s）：<a href="${esc(res.liveUrl)}" target="_blank" rel="noopener">${esc(res.liveUrl)} ↗</a>`);
      } catch (e) {
        setFeedback('err', 'Vercel 部署失敗：' + esc(e.message));
      } finally {
        studioState.busy = false;
        renderStudio(root);
      }
    };

    const previewDepBtn = root.querySelector('#jcaDeployPreviewBtn');
    if (previewDepBtn) previewDepBtn.addEventListener('click', () => runDeploy('preview'));
    const prodDepBtn = root.querySelector('#jcaDeployProdBtn');
    if (prodDepBtn) prodDepBtn.addEventListener('click', () => runDeploy('prod'));
  }

  window.AUTOMATION_STUDIO = {
    mount: async function (root) {
      injectStyles();
      ensureSidebarNav();
      syncSidebarActive();
      root.innerHTML = '<div class="jca-card">⏳ 正在載入自動化中心狀態...</div>';
      try {
        await refreshAll();
      } catch (e) {
        setFeedback('err', '初始化載入失敗：' + esc(e.message));
      }
      renderStudio(root);
    },
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      injectStyles();
      ensureSidebarNav();
      syncSidebarActive();
    });
  } else {
    injectStyles();
    ensureSidebarNav();
    syncSidebarActive();
  }
  window.addEventListener('hashchange', syncSidebarActive);
})();
