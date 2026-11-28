# 16 ── colours: every green (icons, chips, switches, rings) now uses the progress-bar colour (white; dark ink on the light theme)
rep(":root { --brand: #507843; --brand-light: #7bb16b; }", ":root { --brand: var(--yo-ink); --brand-light: var(--yo-ink); }")
s = s.replace('--d-primary-container: #2b3a27', '--d-primary-container: #2a2c33').replace('--d-primary-container: #DCEBD6', '--d-primary-container: #E8E8F1')
s = s.replace('--d-on-primary-container: #10240B', '--d-on-primary-container: #1B1B1F')
s = s.replace('rgba(80,120,67,', 'rgba(var(--yo-rgb),').replace('rgba(123,177,107,', 'rgba(var(--yo-rgb),').replace('rgba(74,222,128,', 'rgba(var(--yo-rgb),')
s = s.replace('#507843', 'var(--yo-ink)').replace('#4ade80', 'var(--yo-ink)')
rep("</head>", """<style id="yo-colour-css">
  .lyrics-view.holding { box-shadow: inset 0 0 0 2px var(--hi); transition: box-shadow 1.3s ease-out; }
</style>
</head>""")
