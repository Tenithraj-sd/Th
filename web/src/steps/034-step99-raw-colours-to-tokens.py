# 99 ── part 47: remaining raw colours in CSS -> tokens (outside the theme block; semantic colours stay raw)
import re as _re
_SURF = {'0f1115':'bg','121316':'bg','16181e':'surface','17181c':'surface','1f2128':'surface','1c1d24':'surface','1d1f26':'surface','f5f5fa':'surface','ffffff':'surface',
  '2a2c35':'surface-2','2a2c33':'surface-2','24262f':'surface-2','efeff6':'surface-2','ececf4':'surface-2','e8e8f1':'surface-3','e3e3ec':'surface-3','d9d9e5':'surface-3','dedee9':'surface-3','d0d0de':'surface-3',
  '33353f':'surface-3','3b3e4a':'surface-3','2f323d':'ctl','343642':'ctl','3a3c45':'ctl','d2d2de':'ctl','d9d9e3':'ctl','c7c5d0':'ctl','507843':'hi','2f4a28':'hi','35502c':'ctl','1e3a4a':'ctl','333333':'surface-3','3a3a3a':'surface-3','292929':'surface-2'}
_TXT = {'1b1b1f':'text','e4e2e6':'text','f5f5fa':'text','e8e8f1':'text','ededed':'text','c7c5d0':'text-2','b4b2bd':'text-2','cfd0da':'text-2','d9d9e3':'text-2','c9c9c9':'text-2','5a5a66':'text-2','4a4a58':'text-2','46464f':'text-2','d6ebcc':'text-2','e5e7eb':'text-2','9ca3af':'text-3','8a8a8a':'text-3','9a9a9a':'text-3','aeb1b2':'text-3','292929':'on-hi'}
_decl = _re.compile(r'([a-zA-Z-]+)(\s*:\s*)([^;{}]*?#[0-9a-fA-F]{6}\b[^;{}]*)')
def _fix(m):
    prop, sep, val = m.group(1), m.group(2), m.group(3)
    if prop.startswith('--') or 'shadow' in prop or 'gradient' in val: return m.group(0)
    txt = prop in ('color', 'fill', 'stroke', 'caret-color')
    def hx(h):
        k = h.group(1).lower(); tab = _TXT if txt else _SURF
        if not txt and k in _SURF and prop.startswith(('border', 'outline')): return 'var(--ctl)' if _SURF[k] != 'bg' else 'var(--ctl)'
        return 'var(--%s)' % tab[k] if k in tab else h.group(0)
    return prop + sep + _re.sub(r'#([0-9a-fA-F]{6})\b', hx, val)
def _style(m):
    return m.group(0) if 'id="yo-theme-css"' in m.group(1) else m.group(1) + _decl.sub(_fix, m.group(2)) + m.group(3)
s = _re.sub(r'(<style[^>]*>)(.*?)(</style>)', _style, s, flags=_re.S)
