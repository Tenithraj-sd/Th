# 64 ── tour polish: the phone back button ends a running tour first; the skip note line on the tour card
rep("    window.Capacitor.Plugins.App.addListener('backButton', () => {\n      if (window.__closeMiniNav && window.__closeMiniNav()) return;",
    "    window.Capacitor.Plugins.App.addListener('backButton', () => {\n      if (window.__tourStop && window.__tourStop()) return;\n      if (window.__closeMiniNav && window.__closeMiniNav()) return;")
rep("</head>", """<style id="yo-tour-note-css">
  .yt-card .yt-note { margin-top: 6px; font-size: .74rem; color: rgba(255,255,255,.55); }
  .yt-card .yt-note:empty { display: none; }
</style>
</head>""")
