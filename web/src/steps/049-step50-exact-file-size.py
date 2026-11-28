# 50 ── exact file size: every track carries its real byte size (collected by the scan, `size` in LibraryEngine.ui);
#        track details show it, the storage card sums it (no more estimate from the track length)
rep("      row('time', 'Duration', s.duration ? fmt(s.duration) : 'Unknown', !s.duration),\n",
    "      row('time', 'Duration', s.duration ? fmt(s.duration) : 'Unknown', !s.duration),\n      row('format', 'File size', s.size ? exactSize(s.size) : 'Unknown', !s.size),\n")
rep("  function openTrackInfo(s) {", """  function exactSize(n) {                           /* 4.52 MB (4,741,230 bytes) */
    n = Number(n) || 0; const u = ['B', 'KB', 'MB', 'GB']; let i = 0, v = n;
    while (v >= 1024 && i < 3) { v /= 1024; i++; }
    return (i ? v.toFixed(2) : String(v)) + ' ' + u[i] + ' (' + n.toLocaleString('en-US') + ' bytes)';
  }
  function openTrackInfo(s) {""")
