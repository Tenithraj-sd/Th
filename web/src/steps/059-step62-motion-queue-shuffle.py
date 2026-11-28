# 62 ── MOTION + QUEUE SHUFFLE (motion.js). One duration (460 ms) + one curve for mini player <-> player page, queue handle <-> queue page and the
#        shuffle. Shared-element expand / collapse (clip-path + flying cover), interruptible, drag-to-close hands its offset to the animation.
#        Shuffle button: left of the drag handle in every queue row AND left of the trash button in the queue header; riffle animation (FLIP).
_mo = read('features/motion/motion.js')
import re as _re
_parts = _re.split(r'/\*@@(\w+)\*/\n', _mo); MO = {_parts[i]: _parts[i + 1] for i in range(1, len(_parts), 2)}
assert set(MO) == {'PLAYER', 'QUEUE_OPEN', 'QUEUE_CLOSE'}
def splice(a_anchor, b_anchor, new):
    global s
    assert s.count(a_anchor) == 1 and s.count(b_anchor) == 1, 'splice anchor: ' + a_anchor[:60]
    a = s.index(a_anchor); b = s.index(b_anchor)
    assert a < b
    s = s[:a] + new + s[b:]
splice("  function openPlayer() {\n    selExit();", "  playBtn.addEventListener('click', togglePlay);\n", MO['PLAYER'])
splice("  function openQueue() {\n", "  const QUEUE_TAIL_HTML", MO['QUEUE_OPEN'])
splice("  function closeQueue() {\n", "  queueBackdrop.addEventListener('click', closeQueue);", MO['QUEUE_CLOSE'])
rep("            <button class=\"queue-icon-btn\" id=\"queueClearBtn\"",
    "            <button class=\"queue-icon-btn\" id=\"queueShuffleBtn\" type=\"button\" aria-label=\"Shuffle queue\" title=\"Shuffle queue\"><svg viewBox=\"0 0 24 24\"><polyline points=\"16 3 21 3 21 8\"/><line x1=\"4\" y1=\"20\" x2=\"21\" y2=\"3\"/><polyline points=\"21 16 21 21 16 21\"/><line x1=\"15\" y1=\"15\" x2=\"21\" y2=\"21\"/><line x1=\"4\" y1=\"4\" x2=\"9\" y2=\"9\"/></svg></button>\n            <button class=\"queue-icon-btn\" id=\"queueClearBtn\"")
rep("    const item = e.currentTarget;\n    const isDrag = !!e.target.closest('.queue-drag-handle');",
    "    if (e.target.closest('.queue-shuffle-btn')) return;      /* the shuffle button is a plain button: no swipe / drag gesture, no pointer capture */\n    const item = e.currentTarget;\n    const isDrag = !!e.target.closest('.queue-drag-handle');")
rep("</head>", """<style id="yo-motion-css">
  :root { --yo-dur: 460ms; --yo-ease: cubic-bezier(0.32, 0.72, 0, 1); }   /* mirrors MO_DUR / MO_EASE in the script */
  .player-overlay, .player-overlay.open, .player-overlay.closed { transform: translateZ(0); transition: none; visibility: hidden; will-change: auto; }
  .player-overlay.open, .player-overlay.yo-anim { visibility: visible; }
  .player-overlay.yo-anim { will-change: clip-path, opacity; }
  .player-overlay.yo-flying .media-card { visibility: hidden; }
  .mini-player.yo-art-hide .mini-art { visibility: hidden; }
  .yo-fly { position: absolute; z-index: 140; overflow: hidden; transform-origin: 0 0; pointer-events: none; background: #222; will-change: transform; }
  .yo-fly img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .queue-panel { transform: none; transition: none; visibility: hidden; }
  .queue-panel.open, .queue-panel.yo-anim { visibility: visible; }
  .queue-panel.yo-anim { will-change: clip-path, opacity; }
  .queue-backdrop { transition: none; visibility: hidden; }
  .queue-backdrop.show, .queue-backdrop.yo-anim { visibility: visible; }
  .queue-list.yo-shuffling { pointer-events: none; }
  .queue-shuffle-btn { width: 2.4rem; height: 2.5rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; color: var(--text-sub); opacity: .85; border-radius: .5rem; -webkit-tap-highlight-color: transparent; touch-action: manipulation; transition: opacity .15s, background .15s, transform .15s; }
  .queue-shuffle-btn svg { width: 1.15rem; height: 1.15rem; }
  .queue-shuffle-btn:active { background: var(--surface-2); opacity: 1; transform: scale(.9); }
  .queue-item.active .queue-shuffle-btn { color: var(--hi); }
  .queue-row-wrapper.will-delete .queue-item .queue-shuffle-btn { color: rgba(255,255,255,.75); }
  #queueShuffleBtn.queue-icon-btn { width: 3.5rem !important; height: 3.5rem !important; }
  #queueShuffleBtn.queue-icon-btn svg { width: 1.6rem !important; height: 1.6rem !important; }
  #queueShuffleBtn.pop svg { animation: yoShuffle var(--yo-dur) var(--yo-ease); }
  @keyframes yoShuffle { 0% { transform: rotate(0) scale(1); } 40% { transform: rotate(-14deg) scale(1.2); } 100% { transform: rotate(0) scale(1); } }
  @media (prefers-reduced-motion: reduce) { #queueShuffleBtn.pop svg { animation: none; } }
</style>
</head>""")
