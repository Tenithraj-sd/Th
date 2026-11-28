# 49 ── practical gesture tour (tour.js) replaces the old "Gesture guide" sheet
_a = s.index("  function openGestureGuide() {"); _b = s.index("  function runSongAction(k, s, plId) {", _a)
s = s[:_a] + read('features/tour/gesture-tour.js') + s[_b:]
rep("</head>", """<style id="yo-tour-css">
  .yt-root { position: absolute; inset: 0; z-index: 950; pointer-events: none; display: none; }
  .yt-root.on { display: block; }
  .yt-spot { position: absolute; border: 2px solid #fff; border-radius: 16px; pointer-events: none; opacity: 0; box-shadow: 0 0 0 3px rgba(255,255,255,.18), 0 0 26px rgba(255,255,255,.35); transition: left .2s, top .2s, width .2s, height .2s, opacity .2s; animation: yt-ring 1.6s ease-in-out infinite; }
  @keyframes yt-ring { 50% { box-shadow: 0 0 0 7px rgba(255,255,255,.1), 0 0 34px rgba(255,255,255,.5); } }
  .yt-hand { position: absolute; width: 0; height: 0; opacity: 0; pointer-events: none; transition: opacity .2s; }
  .yt-hand i { position: absolute; left: -23px; top: -23px; width: 46px; height: 46px; border-radius: 50%; background: rgba(255,255,255,.9); box-shadow: 0 0 0 6px rgba(255,255,255,.25), 0 8px 20px rgba(0,0,0,.55); }
  .yt-hand.k-swipe i { animation: yt-swipe 2.1s ease-in-out infinite; }
  .yt-hand.k-slide i { animation: yt-slide 2.4s ease-in-out infinite; }
  .yt-hand.k-tap i { animation: yt-tap 1.4s ease-in-out infinite; }
  .yt-hand.k-dtap i { animation: yt-dtap 1.6s ease-in-out infinite; }
  .yt-hand.k-hold i { animation: yt-hold 2.2s ease-in-out infinite; }
  @keyframes yt-swipe { 0% { opacity: 0; transform: translate(0,0) scale(1.2); } 14% { opacity: 1; transform: translate(0,0) scale(.88); } 24% { transform: translate(0,0) scale(.88); }
    72% { opacity: 1; transform: translate(var(--dx), var(--dy)) scale(.88); } 88%, 100% { opacity: 0; transform: translate(var(--dx), var(--dy)) scale(1.1); } }
  @keyframes yt-slide { 0% { opacity: 0; transform: translate(0,0) scale(1.2); } 12% { opacity: 1; transform: translate(0,0) scale(.88); box-shadow: 0 0 0 6px rgba(255,255,255,.25), 0 8px 20px rgba(0,0,0,.55); }
    40% { transform: translate(0,0) scale(.88); box-shadow: 0 0 0 16px rgba(255,255,255,.22), 0 8px 20px rgba(0,0,0,.55); } 75% { opacity: 1; transform: translate(var(--dx), var(--dy)) scale(.88); } 90%, 100% { opacity: 0; transform: translate(var(--dx), var(--dy)) scale(1.1); } }
  @keyframes yt-tap { 0%, 100% { opacity: .85; transform: scale(1); } 40% { opacity: 1; transform: scale(.8); } 70% { transform: scale(1.12); } }
  @keyframes yt-dtap { 0%, 100% { opacity: .85; transform: scale(1); } 15% { opacity: 1; transform: scale(.8); } 30% { transform: scale(1.05); } 45% { transform: scale(.8); } 62% { transform: scale(1.1); } }
  @keyframes yt-hold { 0% { opacity: .85; transform: scale(1); box-shadow: 0 0 0 6px rgba(255,255,255,.25), 0 8px 20px rgba(0,0,0,.55); } 25% { opacity: 1; transform: scale(.82); } 80% { transform: scale(.82); box-shadow: 0 0 0 22px rgba(255,255,255,.18), 0 8px 20px rgba(0,0,0,.55); } 100% { opacity: .85; transform: scale(1); } }
  .yt-card { position: absolute; left: 12px; right: 12px; pointer-events: auto; background: #1b1b1b; color: #fff; border: 1px solid rgba(255,255,255,.16); border-radius: 22px; padding: 14px 16px 14px; box-shadow: 0 14px 38px rgba(0,0,0,.65); font-family: Inter, system-ui, sans-serif; }
  .yt-card.top { top: calc(env(safe-area-inset-top, 0px) + 50px); bottom: auto; }
  .yt-card.bottom { bottom: calc(var(--safe-bot, 0px) + 100px); top: auto; }
  .yt-card.done { border-color: #fff; }
  .yt-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
  .yt-n { font-size: .7rem; font-weight: 800; letter-spacing: .08em; color: rgba(255,255,255,.6); }
  .yt-skip { font: 700 .76rem Inter, system-ui, sans-serif; color: rgba(255,255,255,.75); padding: .3rem .5rem; border-radius: 8px; }
  .yt-card h3 { margin: 0 0 4px; font-size: 1.05rem; font-weight: 800; }
  .yt-card p { margin: 0; font-size: .84rem; line-height: 1.4; color: rgba(255,255,255,.78); }
  .yt-ok { display: none; margin-top: 8px; font-weight: 800; font-size: .86rem; } .yt-ok.on { display: block; }
  .yt-ok::before { content: "\\2713  "; }
  .yt-act { display: flex; justify-content: space-between; gap: 10px; margin-top: 12px; }
  .yt-btn { font: 800 .85rem Inter, system-ui, sans-serif; padding: .6rem 1.1rem; border-radius: 9999px; background: #fff; color: #111; }
  .yt-btn.ghost { background: rgba(255,255,255,.14); color: #fff; }
  .yt-extra:empty { display: none; }
  .yt-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  .yt-chip { font: 700 .8rem Inter, system-ui, sans-serif; padding: .5rem .95rem; border-radius: 9999px; background: rgba(255,255,255,.14); color: #fff; border: 1px solid rgba(255,255,255,.22); }
  .yt-chip:active { transform: scale(.96); }
  .yt-hand.two i::after { content: ""; position: absolute; left: 62px; top: 0; width: 46px; height: 46px; border-radius: 50%; background: rgba(255,255,255,.9); box-shadow: 0 0 0 6px rgba(255,255,255,.25), 0 8px 20px rgba(0,0,0,.55); }
  .yt-qh { margin: 14px 0 4px; font-size: .72rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; opacity: .6; }
</style>
</head>""")
