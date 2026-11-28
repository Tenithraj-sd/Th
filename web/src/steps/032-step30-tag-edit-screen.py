# 30 ── part 41: tag edit screen (Title, Singer(s), Album, Year, Music director, Lyricist, Genre) -> libStore.edit (edits only, the file is never changed)
rep("        ${lyrBlock}\n      </div>`,", "        ${lyrBlock}\n        ${libStore && s._t ? `<button class=\"sheet-action te-open\" data-edit type=\"button\">${ICON.note}<span>Edit tags</span></button>` : ''}\n      </div>`,")
rep("        body.querySelectorAll('.tlink').forEach(b => b.addEventListener('click', () => {", "        const _eb = body.querySelector('[data-edit]'); if (_eb) _eb.addEventListener('click', () => { buzz(8); openTagEdit(s); });\n        body.querySelectorAll('.tlink').forEach(b => b.addEventListener('click', () => {")
rep("    if (plId) acts.push({ k: 'remove'", "    if (libStore && s._t) acts.push({ k: 'edit', t: 'Edit tags', i: ICON.note });\n    if (plId) acts.push({ k: 'remove'")
rep("    else if (k === 'info') openTrackInfo(s);", "    else if (k === 'info') openTrackInfo(s);\n    else if (k === 'edit') openTagEdit(s);")
TAGJS = r"""  /* ===== edit tags: Title, Singer(s), Album, Year, Music director, Lyricist, Genre (saved in yo only; the music file is never changed) ===== */
  const TE_FIELDS = [['title', 'Title', 'text'], ['artist', 'Singer(s), separated by commas', 'text'], ['album', 'Album', 'text'], ['year', 'Year', 'num'],
    ['composer', 'Music director', 'text'], ['lyricist', 'Lyricist', 'text'], ['genre', 'Genre', 'text']];
  function openTagEdit(s) {
    const t = s && s._t;
    if (!libStore || !t) { showToast('Editing is not available here'); return; }
    const edited = Array.isArray(t.edits) ? t.edits : [], fileV = t.tagv || {};
    const cur = k => { const v = t[k]; return v == null || v === 0 ? '' : String(v); };
    const fileVal = k => { const v = fileV[k]; return v == null || v === 0 ? '' : String(v); };
    const field = ([k, label, ty]) => `<label class="te-f"><span>${label}${edited.includes(k) ? '<i class="te-ed">edited</i>' : ''}</span>
        <input data-k="${k}" type="text" ${ty === 'num' ? 'inputmode="numeric" maxlength="4"' : ''} value="${escapeHtml(cur(k))}" autocomplete="off" autocapitalize="off" spellcheck="false"></label>`
      + (edited.includes(k) ? `<p class="te-file">File says: ${escapeHtml(fileVal(k)) || 'nothing'}</p>` : '');
    openSheet(`<div style="min-width:0"><h3 id="sheetTitle">Edit tags</h3><p class="sheet-sub ellipsis">${escapeHtml(s.title)}</p></div>`,
      `<div class="te">${TE_FIELDS.map(field).join('')}
        <p class="te-help">Saved in yo only, the music file is not changed. Empty a field to use what the file says.</p>
        <div class="action-row te-foot">${edited.length ? '<button class="btn-pill" type="button" data-reset>Reset all</button>' : ''}<button class="btn-pill primary" type="button" data-save>Save</button></div></div>`,
      body => {
        const save = () => {
          const patch = {}; let n = 0, bad = '';
          body.querySelectorAll('input[data-k]').forEach(inp => {
            const k = inp.dataset.k, v = inp.value.trim();
            if (v === cur(k)) return;
            if (k === 'year') { if (v && !/^\d{4}$/.test(v)) { bad = 'Year must be 4 digits'; return; } patch.year = v ? Number(v) : null; }
            else patch[k] = v || null;
            n++;
          });
          if (bad) { showToast(bad); return; }
          if (!n) { closeSheet(); return; }
          closeSheet(); buzz(8);
          libStore.edit([s.id], patch).then(() => showToast('Tags saved')).catch(() => showToast('Could not save the tags'));
        };
        body.querySelector('[data-save]').addEventListener('click', save);
        body.querySelectorAll('input[data-k]').forEach(inp => inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); save(); } }));
        const rs = body.querySelector('[data-reset]');
        if (rs) rs.addEventListener('click', () => {
          closeSheet(); buzz(8);
          libStore.resetEdits([s.id]).then(() => showToast('Back to the file tags')).catch(() => showToast('Could not reset'));
        });
      });
  }
  function showLyricsFor(s) {"""
rep("  function showLyricsFor(s) {", TAGJS)
rep("</head>", """<style id="yo-p41-css">
  .te-f { display: block; margin: 0 .25rem .55rem; }
  .te-f span { display: block; margin: 0 .2rem .3rem; font: 800 .62rem Inter, system-ui, sans-serif; letter-spacing: .09em; text-transform: uppercase; color: var(--d-text-sub); }
  .te-f input { width: 100%; box-sizing: border-box; padding: .8rem 1rem; border-radius: .85rem; border: 1px solid var(--d-border); background: var(--d-surface-2); color: var(--d-text); font: 600 1rem Inter, system-ui, sans-serif; outline: none; }
  .te-f input:focus { border-color: var(--d-text-sub); }
  .te-ed { margin-left: .5rem; padding: .1rem .45rem; border-radius: 9999px; background: var(--yo-ink); color: var(--yo-on); font-style: normal; font-size: .6rem; letter-spacing: 0; text-transform: none; }
  .te-file { margin: -.25rem .45rem .6rem; font-size: .74rem; color: var(--d-text-sub); overflow-wrap: anywhere; }
  .te-help { margin: .4rem .45rem 0; font-size: .76rem; color: var(--d-text-sub); }
  .te-foot { margin-top: .8rem; }
  .te-open { margin-top: .75rem; }
</style>
</head>""")

rep("</head>", """<style id="yo-theme-css">
  /* ===== yo colour plan (part 47): Stone #949191 / Moss #434743 / Sand #c1c0b5. One source of truth. ===== */
  :root {
    --bg: #121412; --surface: #1A1D1A; --surface-2: #232723; --surface-3: #2E322E;
    --ctl: #434743; --hi: #949191; --on-hi: #121412;
    --text: #ECEBE4; --text-2: #c1c0b5; --text-3: #949191; --hi-rgb: 148,145,145;
    --heart: #F43F5E; --danger: #F87171; --vol: #6d925b; --addq: #7DD3FC; --tint-red: #44292D; --tint-blue: #24394A;
    --r-ctl: 16px; --r-card: 20px; --r-sheet: 28px; --ring: 2px; --shadow-float: 0 8px 22px rgba(0,0,0,.35);
  }
  .phone.light {
    --bg: #F3F2EB; --surface: #FBFAF6; --surface-2: #E9E8DE; --surface-3: #DAD9CD;
    --ctl: #c1c0b5; --hi: #434743; --on-hi: #F3F2EB;
    --text: #1B1D1B; --text-2: #434743; --text-3: #625F5B; --hi-rgb: 67,71,67;
    --danger: #DC2626; --addq: #0369A1; --tint-red: #F8DEDF; --tint-blue: #D7E9F5;
  }
  /* old variables follow the tokens */
  :root, .phone, .phone.light, .dashboard, .phone.light .dashboard, .sheet, .phone.light .sheet {
    --d-bg: var(--bg); --d-surface: var(--surface); --d-surface-2: var(--surface-2); --d-surface-3: var(--surface-3);
    --d-text: var(--text); --d-text-sub: var(--text-2); --d-border: var(--ctl);
    --d-primary: var(--hi); --d-primary-container: var(--hi); --d-on-primary-container: var(--on-hi);
    --yo-ink: var(--hi); --yo-on: var(--on-hi); --yo-rgb: var(--hi-rgb);
    --brand: var(--hi); --brand-light: var(--hi);
    --p-primary: var(--hi); --p-surface: var(--surface-2); --p-surface2: var(--surface-3);
    --sd-1: var(--surface-2); --sd-2: var(--surface-3); --sd-3: var(--ctl); --sd-bar: var(--surface);
    --sd-blue: var(--tint-blue); --sd-red: var(--tint-red);
    --accent: var(--hi);
  }
  .phone, body { background: var(--bg); color: var(--text); }
  .mini-player, .phone.light .mini-player { background: var(--surface); border: 2px solid var(--ctl); box-shadow: var(--shadow-float); }
  .mini-player .mini-progress { background: var(--surface-3) !important; }

  /* ---- controls = the mini player ---- */
  .mini-btn { background: var(--hi); color: var(--on-hi); border: 0; border-radius: 50%; width: 46px; height: 46px; box-shadow: none; transition: border-radius .25s ease, transform .2s; }
  .mini-btn.playing { border-radius: var(--r-ctl); }
  #miniPlayBtn, #miniPlayBtn.playing { background: var(--hi); color: var(--on-hi); }
  #miniPlayBtn { border-radius: 50%; }
  #miniPlayBtn.playing { border-radius: var(--r-ctl); }
  .song-item.current button, .song-item.current svg, .song-item.current .song-more { color: var(--on-hi); }
  .mini-btn.next-btn { background: var(--surface); color: var(--text-2); border: var(--ring) solid var(--hi); border-radius: 50%; box-sizing: border-box; }
  .hero-play, .album-play { background: var(--hi) !important; color: var(--on-hi) !important; border: 0 !important; border-radius: 50% !important; transition: border-radius .25s ease; }
  .hero-play.on, .phone.playing .hero-play, .album-play.on, .album-play.playing { border-radius: var(--r-ctl) !important; }
  [data-act="play"], [data-act="playall"], [data-af-play], [data-cplay], [data-sf-play], .btn-pill.primary, .ph-pill.armed { background: var(--hi) !important; color: var(--on-hi) !important; border: 0 !important; border-radius: 9999px !important; }
  .btn-pill { background: var(--ctl); color: var(--text); border: 0; }
  /* full player: play = circle paused / rounded square playing; prev, next, toggles = ring */
  .controls .btn-play { background: var(--hi); color: var(--on-hi); border-radius: 50%; box-shadow: var(--shadow-float); }
  .controls .btn-play.playing { background: var(--hi); color: var(--on-hi); border-radius: 32px; box-shadow: var(--shadow-float); }
  .controls .btn-solid, .controls .btn-solid:hover, .controls button.round-toggle, .round-toggle[data-mode] { background: var(--surface); color: var(--text-2); border: var(--ring) solid var(--hi); box-shadow: none; box-sizing: border-box; }
  .controls .btn-solid { border-radius: 50%; }   /* previous / next = oval */
  .round-toggle.active-vol { border-color: var(--vol); }
  .round-toggle__icon--art, .round-toggle__icon--lyrics, .round-toggle__icon--vol { color: var(--text-2); }
  .btn-pill.danger, #queueClearBtn:hover, #queueClearBtn:active { background: var(--tint-red); color: var(--danger); }
  .ss-filter, .phone.light .ss-filter { background: var(--hi) !important; color: var(--on-hi) !important; border: 0 !important; width: 52px; height: 52px; border-radius: var(--r-ctl) !important; opacity: 1 !important; box-shadow: var(--shadow-float); }
  .mini-search, .mini-navbtn, .phone.light .mini-search { background: var(--ctl); color: var(--text-2); border: 0; box-shadow: var(--shadow-float); }
  .mini-navbtn svg { color: var(--text-2); }
  .mini-navbtn[aria-expanded="true"] { background: var(--hi); color: var(--on-hi); }
  .mini-navbtn[aria-expanded="true"] span { color: var(--on-hi); }
  .mini-nav, .nav-hint, .phone.light .mini-nav, .phone.light .nav-hint, .mini-nav-toggle, .phone.light .mini-nav-toggle { background: var(--surface) !important; border: 2px solid var(--ctl); box-shadow: var(--shadow-float); }
  .mini-nav-ind { background: var(--hi); }
  .mini-nav-tab, .mini-nav-tab.search { color: var(--text-2); }
  .mini-nav-tab.active { color: var(--on-hi); }
  .mini-nav-tab.search::before { background: var(--ctl) !important; }
  /* fan options: solid, none faded */
  .pfan.show.has-peek .pf-b:not(.peek) { opacity: 1 !important; }
  .pf-b, .pf-tip { background: var(--ctl) !important; color: var(--text-2) !important; border: 0 !important; box-shadow: var(--shadow-float); }
  .pfan.show .pf-b.peek { background: var(--hi) !important; color: var(--on-hi) !important; }
  .pfan.show .pf-b.current { background: var(--surface-3) !important; color: var(--text) !important; box-shadow: inset 0 0 0 var(--ring) var(--hi); }
  .album-queue { background: var(--ctl) !important; color: var(--text-2) !important; border: 0 !important; }
  /* chips / tabs: off = surface-3, on = hi */
  .af-chip, .srch-tabs button, .af-seg button, .sf-chip, .tinfo-chips span, .ly-actions button, .peek-count { background: var(--surface-3) !important; color: var(--text-2); border: 0; }
  .af-chip.on, .af-seg button.on, .srch-tabs button.on, .af-icon.on { background: var(--hi) !important; color: var(--on-hi) !important; }
  .hero .hero-kicker { background: var(--surface-3) !important; color: var(--text-2) !important; }
  /* switches, bars */
  .switch { background: var(--surface-3); }
  .switch::after { background: var(--text); }
  .settings-row .switch.on, .switch.on { background: var(--hi); }
  .settings-row .switch.on::after, .switch.on::after { background: var(--on-hi); }
  .progress-bar { background: var(--surface-3); }
  .progress-fill { background: var(--hi); }
  .progress-thumb { background: var(--text); box-shadow: none; }
  .progress-bar.vol-mode { background: var(--surface-3) !important; }
  .progress-bar.vol-mode .progress-fill { background: var(--vol); }
  .progress-bar.vol-mode .progress-thumb { background: var(--vol); box-shadow: none; }
  .storage-bar .seg.cache { opacity: 1; background: var(--ctl); }

  /* ---- surfaces ---- */
  .queue-peek, .queue-peek:hover { background: var(--surface) !important; border-color: var(--ctl); }
  .queue-peek:hover { background: var(--surface-2) !important; }
  .queue-peek .peek-handle { background: var(--text-3); opacity: 1; }
  .queue-peek .peek-title { color: var(--text); }
  .queue-peek .peek-count { border: 0; color: var(--text-2); }
  .queue-peek .peek-next, .queue-peek .peek-chev { color: var(--text-2); }
  .sheet, .phone.light .sheet { background: var(--surface); }
  .sheet-grip { background: var(--ctl) !important; }
  .sheet-input input, .te-f input { background: var(--surface-2) !important; border: 2px solid var(--ctl); color: var(--text); }
  .search-result-action.add, .lib-add-btn { background: var(--tint-blue) !important; color: var(--addq); }
  .search-result-action.in-queue, .queue-icon-btn.active, .tinfo-row i, .tinfo-pill.yes, .tinfo-actions button, .ai, .tlink, .settings-section .sec-ico, .settings-icon, .premium-card .pc-ico { background: var(--surface-3) !important; color: var(--text-2); }
  .settings-icon.warn { background: var(--tint-red) !important; color: var(--danger); }
  .sheet-action:active, .tlink:active { background: var(--surface-3) !important; }
  .swipe-hint { background: var(--ctl) !important; border: 0; color: var(--text-2); }
  .swipe-hint.ready { background: var(--hi) !important; color: var(--on-hi); }
  .detail-cover.fav-cover, .playlist-cover.fav { background-color: var(--heart); color: #fff; }
  .playlist-cover, .detail-cover.pl-cover { background-color: var(--ctl); color: var(--text-2); }
  .te-ed { background: var(--hi); color: var(--on-hi); }
  .sf-actrow .sf-show { background: var(--hi); color: var(--on-hi); }
  .hero .hero-kicker { color: var(--text-2); }
  .hero .hero-title, .recent-title { color: var(--text); }
  .hero .hero-sub { color: var(--text-2); }
  /* ---- part 47b: fixed play colour + fixed round-button colours (same in dark and light) ---- */
  :root, .phone, .phone.light { --play: #bcbaa6; --on-play: #121412; --btn: #434743; --on-btn: #bcbaa6; }
  .mini-btn, #miniPlayBtn, #miniPlayBtn.playing, .controls .btn-play, .controls .btn-play.playing, .hero-play, .hero-play.on, .phone.playing .hero-play, .album-play,
  [data-act="play"], [data-act="playall"], [data-af-play], [data-cplay], [data-sf-play] { background: var(--play) !important; color: var(--on-play) !important; }
  .mini-btn.next-btn, .controls .btn-solid, .controls .btn-solid:hover, .controls button.round-toggle, .round-toggle[data-mode],
  .queue-icon-btn.xa-btn, .queue-icon-btn.xa-btn.active, #seekBackBtn, #seekFwdBtn { background: var(--btn) !important; color: var(--on-btn) !important; border: 0 !important; box-shadow: none; }
  /* shapes: previous / next oval; volume, art-lyrics, add, loop, -10, +10 rounded square; sleep timer rounded rectangle */
  .controls button.round-toggle, .round-toggle[data-mode] { border-radius: var(--r-ctl) !important; }
  .queue-icon-btn.xa-btn { border-radius: var(--r-ctl) !important; width: 54px !important; height: 54px !important; aspect-ratio: auto; justify-self: center; }
  #sleepBtn.xa-btn { width: 54px !important; }
  #sleepBtn.xa-btn.timing { width: 88px !important; }
  .queue-icon-btn.xa-btn.active { background: #5C605C !important; }
  /* dark theme: page background #3b3636, player screen + art card #242424 (fixed; no Settings rows for them) */
  .phone:not(.light) { --bg: #3b3636; }
  .phone:not(.light) #queuePanel { background: #3b3636; }
  .phone:not(.light) #playerOverlay, .phone:not(.light) #mediaCard { background: #242424; }
  .mini-btn.next-btn svg, .controls .btn-solid svg, .round-toggle svg, .xa-btn svg { color: var(--on-btn); }
  .round-toggle__icon--art, .round-toggle__icon--lyrics, .round-toggle__icon--vol { color: var(--on-btn); }
  .round-toggle.active-vol { background: #5C605C !important; }
  .queue-item.active { background: var(--surface-3) !important; }
  .queue-item.active .queue-drag-handle { color: var(--hi); }
  .queue-close-btn { width: 52px; height: 52px; border-radius: var(--r-ctl); background: var(--hi); color: var(--on-hi); border: 0; display: grid; place-items: center; flex-shrink: 0; box-shadow: var(--shadow-float); position: absolute; right: 16px; bottom: calc(16px + var(--safe-bot, 0px)); z-index: 5; }
  .queue-list { padding-bottom: 88px; }
  .queue-close-btn svg { width: 26px; height: 26px; }
  .queue-close-btn:active { transform: scale(.92); }
  .nav-scrim, .pfan.dim { background: rgba(8,9,12,.5); }
</style>
</head>""")
