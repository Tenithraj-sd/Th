# 41 ── select bar pushes the page down instead of covering it; Settings groups use the track-row colour
rep("</head>", """<style id="yo-selbar-push-css">
  .dashboard { transition: top .22s cubic-bezier(.2,.8,.2,1); }
  .phone.selecting .dashboard { top: calc(64px + env(safe-area-inset-top, 0px)); }
  .phone.selecting .top-floating-bar { padding-top: .5rem; }
  .settings-group, .phone.light .settings-group { background: var(--d-surface) !important; }
</style>
</head>""")
