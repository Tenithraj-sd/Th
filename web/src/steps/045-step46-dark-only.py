# 46 ── dark only: the light theme is gone (no top-bar theme button, no Theme row in Settings; applyTheme always applies dark)
_a = s.index('      <div class="right-actions">\n        <button class="icon-btn" id="btnTheme"')
_b = s.index('      </div>\n', s.index('</button>', _a)) + len('      </div>\n')
s = s[:_a] + s[_b:]
rep("  const themeIcon = $('themeIcon');\n", "")
_a = s.index("  function applyTheme(light) {"); _b = s.index("  $('btnTheme').addEventListener('click', () => {", _a)
_c = s.index("  });\n", _b) + len("  });\n")
s = s[:_a] + """  function applyTheme() {      /* dark only */
    phone.classList.remove('light');
    if (store.settings.light) { store.settings.light = false; persistSoon(); }
  }
""" + s[_c:]
rep("    label('btnTheme', 'Toggle theme');\n", "")
rep("        case 'theme': applyTheme(!phone.classList.contains('light')); buzz(8); renderSettings(); break;\n", "")
rep("    const isLight = phone.classList.contains('light');\n", "")
rep("        act('theme', 'Theme', 'Switch between dark and light', P.theme, isLight ? 'Light' : 'Dark', 'theme dark light', { chip: true }) +\n", "")
rep("applyTheme(!!store.settings.light);", "applyTheme();")
