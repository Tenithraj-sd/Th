# 61 ── Mid filter fan: bigger option buttons, bigger picked one, bigger label (class pfline on the fan)
rep("      fan = document.createElement('div'); fan.className = 'pfan dim'; fan.setAttribute('aria-hidden', 'true');",
    "      fan = document.createElement('div'); fan.className = 'pfan dim' + (lineMode ? ' pfline' : ''); fan.setAttribute('aria-hidden', 'true');",
    scope=("function initHoldFan(toggle, items, onPick, onTap, opt) {", "    function close() {"))
rep("</head>", """<style id="yo-pfline-css">
  /* Mid filter options = exactly the filter button: 52 x 52, same rounded-square shape (var(--r-ctl)), no enlarging when picked */
  .pfline .pf-b { width: 52px; height: 52px; border-radius: var(--r-ctl) !important; }
  .pfline .pf-b .pf-txt b, .pfline .pf-b .pf-txt b.sm { font-size: 11px; letter-spacing: -.2px; }
  .pfan.show.pfline .pf-b.peek { --s: 1; }
  .pfline .pf-tip { font-size: 15px; padding: 8px 16px; border-radius: 14px; }
</style>
</head>""")
