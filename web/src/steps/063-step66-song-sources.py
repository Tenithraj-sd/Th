# 66 ── Song Sources (Settings > Library > "Song Sources", side page kind 'src'; replaces the old "Music folders" row + sheet)
#   Scan phone storage (plugin scanStorage), Include folders (= remembered folders: addFolder / removeFolder / listFolders),
#   Exclude folders (plugin addExcludedFolder / removeExcludedFolder). Every change runs a FULL scan so the rules apply at once;
#   the rules themselves live in the Kotlin side (FolderFilter + PhoneSource) and apply to every later scan, restarts included.
rep("act('folders', 'Music folders', null, P.folder, '›', 'music folders') + ",
    "act('sources', 'Song Sources', 'Scan storage, include or exclude folders', P.folder, '›', 'song sources scan storage include exclude folders music folders') + ")
rep("        case 'lyrics': openSettingsSide('ly'); break;", "        case 'lyrics': openSettingsSide('ly'); break;\n        case 'sources': openSettingsSide('src'); srcLoad(); break;")
rep("      } else {\n        title = 'Sleep timer options';", "      } else if (window.__side === 'src') {\n        title = 'Song Sources'; body = srcSideHTML(ico, lab, P);\n      } else {\n        title = 'Sleep timer options';")
rep("  function openSleepPicker() {\n", r"""  /* ---- Song Sources ---- */
  const SRC = { inc: [], exc: [], access: true, busy: '' };
  const srcName = p => String(p || '').split('/').filter(Boolean).pop() || String(p || '');
  const srcRedraw = () => { if (window.__side === 'src') renderSettings(); };
  async function srcLoad() {
    const LM = LMP(); if (!LM || !LM.listSources) return;
    try { const r = await LM.listSources(); SRC.inc = (r && r.include) || []; SRC.exc = (r && r.exclude) || []; SRC.access = !r || r.access !== false; } catch (e) { /* keep what we have */ }
    srcRedraw();
  }
  function srcSideHTML(ico, lab, P) {
    const rows = (list, attr) => list.length ? list.map((e, i) =>
      `<button class="settings-row" type="button" ${attr}="${i}" aria-label="Remove ${escapeHtml(srcName(e.path))}">${ico(P.folder)}${lab(escapeHtml(srcName(e.path)), escapeHtml(e.path))}<span class="settings-value chip">Remove</span></button>`).join('')
      : `<div class="settings-row src-none">${lab('None')}</div>`;
    return `<p class="set-side-note">Choose where your songs come from. An Include folder is always scanned, even inside an Exclude folder. When folders overlap, the more specific one wins.</p>
      <div class="settings-group">
        <button class="settings-row" type="button" data-src="scan"${SRC.busy ? ' disabled' : ''}>${ico(P.rescan)}${lab('Scan phone storage', SRC.access ? 'Look through every folder on internal storage for songs' : 'Needs permission to read music and audio')}<span class="settings-value chip">${SRC.busy === 'scan' ? 'Scanning…' : 'Scan'}</span></button>
      </div>
      <h3 class="set-side-h">Include folders</h3>
      <div class="settings-group">${rows(SRC.inc, 'data-src-inc')}
        <button class="settings-row" type="button" data-src="add-inc">${ico(P.folder)}${lab('Add folder', 'Browse phone storage')}<span class="settings-value chip">+</span></button>
      </div>
      <h3 class="set-side-h">Exclude folders</h3>
      <div class="settings-group">${rows(SRC.exc, 'data-src-exc')}
        <button class="settings-row" type="button" data-src="add-exc">${ico(P.folder)}${lab('Add folder', 'Songs inside are left out of the library')}<span class="settings-value chip">+</span></button>
      </div>`;
  }
  async function srcApply(msg) {                     /* full scan so the new rules take effect; one toast with the result */
    SRC.busy = 'apply'; srcRedraw();
    try { const r = await runScan('full', false);
      const parts = []; if (r && r.added) parts.push(r.added + ' added'); if (r && r.removed) parts.push(r.removed + ' removed');
      showToast((msg ? msg + ' · ' : '') + (parts.length ? parts.join(', ') : 'library unchanged'));
    } catch (e) { showToast('Scan failed'); }
    SRC.busy = ''; await srcLoad();
  }
  async function srcScanStorage() {
    const LM = LMP(); if (!LM || !LM.scanStorage) return;
    if (scanBusy || SRC.busy) { showToast('Already scanning…'); return; }
    try { const a = await LM.requestAccess(); if (!a || !a.granted) { SRC.access = false; srcRedraw(); showToast('Allow “Music and audio” in the phone settings to scan'); return; } SRC.access = true; } catch (e) { showToast('Could not ask for permission'); return; }
    SRC.busy = 'scan'; scanBusy = true; srcRedraw(); showToast('Scanning phone storage…');
    try {
      const r = await LM.scanStorage();
      showToast(r && (r.added || r.removed) ? 'Storage scanned · ' + [r.added ? r.added + ' new' : '', r.removed ? r.removed + ' removed' : ''].filter(Boolean).join(', ') : 'Storage scanned · no new songs');
    } catch (e) { showToast(e && e.message ? String(e.message) : 'Storage scan failed'); }
    scanBusy = false; SRC.busy = ''; scheduleRerender(); await srcLoad();
  }
  $('setSide').addEventListener('click', async e => {
    const LM = LMP(); if (!LM) return;
    const btn = e.target.closest('[data-src], [data-src-inc], [data-src-exc]'); if (!btn || btn.disabled) return;
    buzz(8);
    if (btn.dataset.src === 'scan') { srcScanStorage(); return; }
    if (btn.dataset.src === 'add-inc') {
      try { const r = await LM.addFolder(); if (!r || r.cancelled) return; const n = (r.added | 0) + (r.restoredOrUpdated | 0); showToast(n ? plural(n, 'song') + ' added' : 'No new songs in that folder'); } catch (err) { showToast('Could not add the folder'); return; }
      await srcLoad(); srcApply(''); return;
    }
    if (btn.dataset.src === 'add-exc') {
      try { const r = await LM.addExcludedFolder(); if (!r || r.cancelled) return; SRC.exc = r.exclude || SRC.exc; SRC.inc = r.include || SRC.inc; } catch (err) { showToast(err && err.message ? String(err.message) : 'Could not exclude the folder'); return; }
      srcRedraw(); srcApply('Folder excluded'); return;
    }
    if (btn.dataset.srcExc != null) {
      const f = SRC.exc[+btn.dataset.srcExc]; if (!f) return;
      try { const r = await LM.removeExcludedFolder({ key: f.key }); SRC.exc = (r && r.exclude) || []; } catch (err) { showToast('Could not remove the folder'); return; }
      srcRedraw(); srcApply('Folder is scanned again'); return;
    }
    if (btn.dataset.srcInc != null) {
      const f = SRC.inc[+btn.dataset.srcInc]; if (!f) return;
      confirmSheet('Stop scanning “' + srcName(f.path) + '”?', 'Its songs leave the library at the next scan unless another source has them.', 'Remove folder', async () => {
        try { await LM.removeFolder({ uri: f.uri }); } catch (err) { showToast('Could not remove the folder'); return; }
        await srcLoad(); srcApply('Folder removed');
      });
    }
  });
  function openSleepPicker() {
""")
rep("</head>", """<style id="yo-sources-css">
  .set-side-h { font-size: .72rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--d-text-sub); margin: 16px 8px 6px; }
  .src-none { opacity: .55; min-height: 44px; }
  .set-side .settings-row[disabled] { opacity: .6; }
  .set-side .settings-hint { overflow-wrap: anywhere; }
</style>
</head>""")

# (route guide) old Music folders sheet stays in ui.js but is no longer reachable from Settings
