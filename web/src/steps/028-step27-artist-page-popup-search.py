# 27 ── artist page: popup search button above the tabs, solid tabs, tab swipe on the list
rep("  <div class=\"subtabs\" id=\"subTabs\" role=\"tablist\" aria-label=\"Sections\" hidden></div>", """  <div class="subsearch" id="subSearch" hidden>
    <button class="ss-filter" id="ssFilter" type="button" aria-label="Filter" title="Filter"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg></button>
    <button class="ss-filter" id="ssFilterA" hidden type="button" aria-label="Filter" title="Filter"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg></button>
    <div class="ss-bar">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      <input id="ssInput" type="search" inputmode="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Search artists" aria-label="Search artists">
      <button class="ss-x" id="ssClose" type="button" aria-label="Close search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg></button>
    </div>
  </div>""")
rep("function initHoldFan(toggle, items, onPick, onTap) {\n    const host = $('playerOverlay') || phone,", "function initHoldFan(toggle, items, onPick, onTap, opt) {\n    opt = opt || {};\n    const host = opt.host || $('playerOverlay') || phone,")
rep('<div class="pf-b" data-k="${j}" style="left:${ox}px;', '<div class="pf-b${opt.cur && opt.cur(it) ? \' current\' : \'\'}" data-k="${j}" style="left:${ox}px;')
rep("</head>", """<style id="yo-p39b-css">
  /* solid tabs (no transparency) */
  .af-seg button:not(.on), .srch-tabs button:not(.on) { background: #3b3e4a; color: #cfd0da; }
  .phone.light .af-seg button:not(.on), .phone.light .srch-tabs button:not(.on) { background: #D9D9E5; color: #4a4a58; }
  .tab-in-r { animation: tabInR .28s var(--ease) both; }
  .tab-in-l { animation: tabInL .28s var(--ease) both; }
  @keyframes tabInR { from { opacity: 0; transform: translateX(26px); } to { opacity: 1; transform: none; } }
  @keyframes tabInL { from { opacity: 0; transform: translateX(-26px); } to { opacity: 1; transform: none; } }
  /* artist search popup */
  .subsearch { position: absolute; left: max(12px, env(safe-area-inset-left)); right: max(12px, env(safe-area-inset-right)); z-index: 34;
    bottom: calc(12px + var(--safe-bot)); display: flex; justify-content: flex-end; gap: .6rem; pointer-events: none; transition: bottom .4s var(--ease); }
  .subsearch[hidden] { display: none; }
  .mini-player.show ~ .subsearch { bottom: calc(12px + 74px + 8px + var(--safe-bot)); }
  .subsearch > * { pointer-events: auto; }
  .ss-fab, .ss-filter { width: 3rem; height: 3rem; border-radius: 50%; display: grid; place-items: center; background: var(--yo-ink); color: var(--yo-on); box-shadow: 0 8px 22px rgba(0,0,0,.4); transition: transform .15s; }
  .ss-fab svg, .ss-filter svg { width: 1.25rem; height: 1.25rem; }
  .ss-fab:active, .ss-filter:active { transform: scale(.92); }
  /* mini player: paused = round grey button with a white play, playing = rounded square; next = round outlined button */
  /* Artists / Albums filter button: solid grey rounded square, same grey as the play button */
  .album-card[hidden], .playlist-card[hidden], .af-name[hidden], .song-item[hidden], .artist-row[hidden] { display: none !important; }
  .ss-filter[hidden] { display: none; }
  .ss-filter { touch-action: none; -webkit-touch-callout: none; user-select: none; }
  .pf-b .pf-txt b.sm { font-size: 10.5px; letter-spacing: -.2px; }
  .ss-bar { display: none; align-items: center; gap: .55rem; width: 100%; height: 3rem; padding: 0 .4rem 0 1rem; border-radius: 9999px; background: #1c1d24; border: 1px solid #343642; box-shadow: 0 8px 22px rgba(0,0,0,.4); }
  .phone.light .ss-bar { background: #ECECF4; border-color: #D2D2DE; }
  .subsearch.open .ss-fab, .subsearch.open .ss-filter { display: none; }
  .subsearch.open .ss-bar { display: flex; animation: ssIn .22s var(--ease) both; transform-origin: right center; }
  @keyframes ssIn { from { opacity: 0; transform: scale(.9); } to { opacity: 1; transform: none; } }
  .ss-bar > svg { width: 1.1rem; height: 1.1rem; color: var(--d-text-sub); flex: none; }
  .ss-bar input { flex: 1; min-width: 0; background: transparent; border: 0; outline: 0; color: var(--d-text); font-size: 16px; -webkit-appearance: none; appearance: none; }
  .ss-bar input::-webkit-search-cancel-button { display: none; }
  .ss-x { width: 2.2rem; height: 2.2rem; border-radius: 50%; display: grid; place-items: center; background: #3b3e4a; color: #cfd0da; flex: none; }
  .phone.light .ss-x { background: #D9D9E5; color: #4a4a58; }
  .ss-x svg { width: 1rem; height: 1rem; }
  /* artist rows */
  .artist-list { display: flex; flex-direction: column; gap: .4rem; }
  .af-name { background: var(--d-surface-2); border-radius: 1.2rem; padding: .55rem .8rem .55rem .6rem; transition: transform .12s, background .2s; }
  .af-name:active { transform: scale(.985); background: var(--d-surface-3); }
  .af-name .artist-avatar { width: 3rem; height: 3rem; font-weight: 800; }
</style>
</head>""")
