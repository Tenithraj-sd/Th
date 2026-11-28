/*!
 * Aura LibraryStore — the JS side of the library engine (see docs/PLAN.md, PROMPT.md §4 item 1).
 * UMD: browser global `LibraryStore`, CommonJS `require('./library-store.js')`. No dependencies.
 *
 * Holds the library snapshot + deltas coming from the Kotlin plugin (`LocalMusic`) and gives the UI
 * O(1) lookups, albums, artists, search and sorted views. Everything derived is built lazily on first use
 * and then kept up to date incrementally; nothing derived is ever persisted.
 *
 *   const store = await LibraryStore.attach(Capacitor.Plugins.LocalMusic);   // open + snapshot + live deltas
 *   store.on(ev => rerender());                                              // ev.type: load | delta | local | scanProgress | trash
 *   store.get(id); store.sorted('title'); store.search('daft'); store.album(key); store.artists();
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.LibraryStore = factory();
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // ───────────────────────────── text rules (mirror of Kotlin Norm.norm) ─────────────────────────────
  // Java's \s is ASCII-only, so the same explicit class is used here: NBSP & co. become spaces via PUNCT.
  const RE_MARKS = /\p{M}+/gu;
  const RE_APOS = /['\u2019`]/g;
  const RE_PUNCT = /[^\p{L}\p{N} \t\n\x0B\f\r]/gu;
  const RE_WS = /[ \t\n\x0B\f\r]+/g;
  // Han + kana: each character is its own search token. Hangul is space-separated, so it stays word-based.
  const RE_CJK = /[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u{20000}-\u{2fa1f}]/u;

  /** lowercase, no diacritics, no punctuation, single spaces. "Café  Del Mar!" -> "cafe del mar" */
  function norm(s) {
    if (s == null) return '';
    return String(s).normalize('NFD').replace(RE_MARKS, '').toLowerCase()
      .replace(RE_APOS, '').replace(RE_PUNCT, ' ').replace(RE_WS, ' ').trim();
  }

  /** Split an ALREADY normalised string into search tokens (space split, every CJK char separate). */
  function tokenizeNorm(n, out) {
    out = out || [];
    if (!n) return out;
    for (const part of n.split(' ')) {
      if (!part) continue;
      if (!RE_CJK.test(part)) { out.push(part); continue; }
      let run = '';
      for (const ch of part) {
        if (RE_CJK.test(ch)) { if (run) { out.push(run); run = ''; } out.push(ch); } else run += ch;
      }
      if (run) out.push(run);
    }
    return out;
  }

  // ───────────────────────────── small helpers ─────────────────────────────
  const cmpStr = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const cmpNum = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const num = (x, d) => (x == null || x !== x ? d : x);

  function lowerBound(arr, x) {            // first index with arr[i] >= x (strings)
    let lo = 0, hi = arr.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] < x) lo = m + 1; else hi = m; }
    return lo;
  }
  function insertSorted(arr, x) { arr.splice(lowerBound(arr, x), 0, x); }

  /** Tiny LRU on Map insertion order. */
  class LRU {
    constructor(max) { this.max = Math.max(1, max | 0); this.m = new Map(); }
    get size() { return this.m.size; }
    has(k) { return this.m.has(k); }
    peek(k) { return this.m.get(k); }
    get(k) {
      if (!this.m.has(k)) return undefined;
      const v = this.m.get(k); this.m.delete(k); this.m.set(k, v); return v;
    }
    set(k, v) {
      if (this.m.has(k)) this.m.delete(k);
      this.m.set(k, v);
      while (this.m.size > this.max) this.m.delete(this.m.keys().next().value);
      return this;
    }
    delete(k) { return this.m.delete(k); }
    clear() { this.m.clear(); }
    keys() { return Array.from(this.m.keys()); }
  }

  // ───────────────────────────── per-track derived info (cached per immutable object) ─────────────────────────────
  const INFO = new WeakMap();
  function infoOf(t) {
    let i = INFO.get(t);
    if (!i) { i = { nt: norm(t.title), na: norm(t.artist), nal: norm(t.album), tokens: null, hay: null }; INFO.set(t, i); }
    return i;
  }
  function tokensOf(t) {
    const i = infoOf(t);
    if (!i.tokens) {
      const set = new Set();
      const parts = [t.title, t.artist, t.album, t.albumArtist, t.genre, t.composer, t.lyricist];
      if (Array.isArray(t.artists)) for (const a of t.artists) parts.push(a);
      const ns = [];
      for (const p of parts) { const n = norm(p); if (n) { ns.push(n); for (const tok of tokenizeNorm(n)) set.add(tok); } }
      i.tokens = Array.from(set);
      i.hay = ns.join(' ');
    }
    return i.tokens;
  }

  // ───────────────────────────── sort orders (all total: last tie-break is the id) ─────────────────────────────
  function albumOrd(a, b) {
    return cmpNum(num(a.discNo, 1) || 1, num(b.discNo, 1) || 1) ||
      cmpNum(a.trackNo ? a.trackNo : Infinity, b.trackNo ? b.trackNo : Infinity) ||
      cmpStr(infoOf(a).nt, infoOf(b).nt) || cmpStr(a.id, b.id);
  }
  const VIEWS = {
    title: (a, b) => cmpStr(infoOf(a).nt, infoOf(b).nt) || cmpStr(a.id, b.id),
    artist: (a, b) => cmpStr(infoOf(a).na, infoOf(b).na) || cmpStr(infoOf(a).nal, infoOf(b).nal) || albumOrd(a, b),
    album: (a, b) => cmpStr(infoOf(a).nal, infoOf(b).nal) || cmpStr(a.albumKey || '', b.albumKey || '') || albumOrd(a, b),
    recent: (a, b) => cmpNum(num(b.addedAt, 0), num(a.addedAt, 0)) || cmpStr(infoOf(a).nt, infoOf(b).nt) || cmpStr(a.id, b.id),
    played: (a, b) => cmpNum(num(b.lastPlayed, 0), num(a.lastPlayed, 0)) || cmpNum(num(b.playCount, 0), num(a.playCount, 0)) ||
      cmpStr(infoOf(a).nt, infoOf(b).nt) || cmpStr(a.id, b.id)
  };

  const EDIT_TEXT = ['title', 'artist', 'album', 'albumArtist', 'genre', 'composer', 'lyricist'];
  const EDIT_NUM = ['year', 'trackNo', 'discNo'];
  const INCREMENTAL_MAX = 32;     // a delta touching more tracks than this invalidates the sorted views
  const INDEX_DROP = 1000;        // ... and more than this drops albums / artists / search too (rebuilt lazily)
  const SUBSTRING_MAX = 400;      // substring scan only for libraries this small
  const BUFFER_MAX = 2000;

  function own(t) {
    if (!t || typeof t.id !== 'string') return null;
    if (!Array.isArray(t.artists)) t.artists = [];
    if (t.state == null) t.state = 'active';
    if (Object.isFrozen(t)) return t;
    Object.freeze(t.artists);
    return Object.freeze(t);
  }

  // ═════════════════════════════════════════════════════════════════════════════
  class LibraryStore {
    constructor(opts) {
      this.opts = opts || {};
      this.tracks = new Map();
      this.seq = null;              // null = nothing loaded yet
      this.generation = null;
      this.artUrl = null;
      this.ver = 0;                 // bumps on every state change; cache key for consumers
      this.info = null;             // last open() result
      this._listeners = new Set();
      this._loading = false; this._buf = []; this._bufOverflow = false;
      this._hidden = new Map();     // id -> {obj, token}: optimistic hides that can still be rolled back
      this._lm = null; this._handles = [];
      this._rsCur = null; this._rsNext = null;
      this._inflight = new Map();
      this.covers = new LRU(this.opts.coverCache || 200);
      this.lyricsCache = new LRU(this.opts.lyricsCache || 20);
      this._resetDerived();
    }

    static create(opts) { return new LibraryStore(opts); }
    /** Convenience: new store, attached to the plugin, resolved after the first snapshot is loaded. */
    static async attach(LM, opts) { const s = new LibraryStore(opts); await s.attach(LM, opts); return s; }

    _resetDerived() {
      this._alb = null; this._albCache = new Map(); this._albList = null;
      this._art = null; this._artName = null; this._artList = null;
      this._tok = null;
      this._views = { title: null, artist: null, album: null, recent: null, played: null };
      this._allArr = null; this._mapped = {};
    }

    // ───────────────────────────── basic access ─────────────────────────────
    get size() { return this.tracks.size; }
    get loaded() { return this.seq != null; }
    get(id) { return this.tracks.get(id); }
    byId(id) { return this.tracks.get(id); }
    has(id) { return this.tracks.has(id); }
    all() { return this._allArr || (this._allArr = Array.from(this.tracks.values())); }
    on(fn) { this._listeners.add(fn); return () => this._listeners.delete(fn); }
    _notify(ev) { for (const fn of Array.from(this._listeners)) { try { fn(ev); } catch (e) { this._warn('listener threw', e); } } }
    _warn(msg, e) { if (this.opts.onWarn) this.opts.onWarn(msg, e); }
    _bump() { this.ver++; this._allArr = null; this._mapped = {}; }

    coverUrl(t) {
      if (!t || !t.art || this.artUrl == null) return null;
      return this.artUrl + 't/' + t.art + '.jpg';
    }

    // ───────────────────────────── load / delta ─────────────────────────────
    /** Start buffering delta events (call before fetching a snapshot). Idempotent. */
    beginLoad() { if (!this._loading) { this._loading = true; this._buf = []; this._bufOverflow = false; } }
    _abortLoad() { this._loading = false; this._buf = []; this._bufOverflow = false; }

    /** Install a snapshot `{seq, generation, tracks}`. Buffered events newer than the snapshot are applied afterwards. */
    load(snap) {
      if (!snap || !Array.isArray(snap.tracks)) throw new TypeError('LibraryStore.load: snapshot.tracks missing');
      const m = new Map();
      for (const raw of snap.tracks) { const t = own(raw); if (t) m.set(t.id, t); }
      this.tracks = m;
      this.seq = Number(snap.seq) || 0;
      this.generation = snap.generation == null ? null : snap.generation;
      this._resetDerived();
      this._hidden.clear(); this.lyricsCache.clear();
      this._bump();
      this._loading = false;
      const buf = this._buf.sort((a, b) => a.seq - b.seq);
      let needResync = this._bufOverflow, drained = 0;
      this._buf = []; this._bufOverflow = false;
      for (const ev of buf) {
        if (ev.reload) { needResync = true; break; }
        if (ev.seq <= this.seq) continue;
        const r = this.applyDelta(ev);
        if (r.ok) drained++; else if (r.gap || r.reload) { needResync = true; break; }
      }
      this._notify({ type: 'load', seq: this.seq, count: this.tracks.size });
      return { ok: true, seq: this.seq, count: this.tracks.size, drained, needResync };
    }

    /**
     * Apply a `libraryChanged` event. Returns {ok} | {stale} | {gap} | {reload} | {buffered} | {invalid}.
     * seq == last+1 -> apply; seq <= last -> stale (ignored); seq > last+1 -> gap; {reload:true} -> reload
     * (always, whatever the seq: a restored backup can lower it). The caller re-opens on gap / reload.
     */
    applyDelta(d) {
      if (!d || typeof d !== 'object') return { invalid: true };
      if (d.reload) return { reload: true };
      if (typeof d.seq !== 'number') return { invalid: true };
      if (this._loading) {
        if (this._buf.length >= BUFFER_MAX) { this._bufOverflow = true; this._buf = []; }
        else this._buf.push(d);
        return { buffered: true };
      }
      if (this.seq == null) return { gap: true, expected: null };
      if (d.seq <= this.seq) return { stale: true };
      if (d.seq !== this.seq + 1) return { gap: true, expected: this.seq + 1 };

      const up = new Map();
      for (const raw of (d.added || [])) { const t = own(raw); if (t) up.set(t.id, t); }
      for (const raw of (d.updated || [])) { const t = own(raw); if (t) up.set(t.id, t); }
      const rem = [];
      for (const id of (d.removedIds || [])) if (typeof id === 'string' && !up.has(id)) rem.push(id);
      for (const id of up.keys()) this._hidden.delete(id);
      for (const id of rem) this._hidden.delete(id);
      const counts = { added: 0, updated: 0, removed: 0 };
      for (const id of up.keys()) { if (this.tracks.has(id)) counts.updated++; else counts.added++; }
      for (const id of rem) if (this.tracks.has(id)) counts.removed++;
      this.seq = d.seq;
      if (up.size || rem.length) {
        this._mutate(Array.from(up.values()), rem);
        this._notify({ type: 'delta', seq: this.seq, local: false, ...counts, removedIds: rem.slice() });   /* ids the plugin confirmed as removed, including ones already hidden optimistically */
      }
      return { ok: true, seq: this.seq, ...counts };
    }

    // ───────────────────────────── the one mutation path ─────────────────────────────
    /** upserts: new immutable Track objects; removals: ids. Keeps every built structure in step. */
    _mutate(upserts, removals) {
      const up = new Map(); for (const t of upserts) up.set(t.id, t);
      const rem = []; for (const id of removals) if (!up.has(id)) rem.push(id);
      const touched = up.size + rem.length;
      if (!touched) return;
      const inc = touched <= INCREMENTAL_MAX;
      if (touched > INDEX_DROP) { this._alb = null; this._art = null; this._artName = null; this._tok = null; this._albCache.clear(); this._albList = null; this._artList = null; }
      if (!inc) this._views = { title: null, artist: null, album: null, recent: null, played: null };

      // 1. take the OLD objects out of every derived structure (the map still holds them: sorted views compare through it)
      const olds = [];
      for (const id of rem) { const o = this.tracks.get(id); if (o) olds.push(o); }
      for (const id of up.keys()) { const o = this.tracks.get(id); if (o) olds.push(o); }
      for (const o of olds) this._unindex(o, inc);
      // 2. the map itself
      for (const id of rem) this.tracks.delete(id);
      for (const [id, t] of up) this.tracks.set(id, t);
      // 3. put the NEW objects in
      for (const t of up.values()) this._index(t, inc);

      for (const o of olds) {                                   // lyrics cache follows the track's lyrics kind
        const n = up.get(o.id);
        if (!n || n.lyrics !== o.lyrics) this.lyricsCache.delete(o.id);
      }
      if (this._tok) this._compactTokens(false);
      this._bump();
    }

    _index(t, inc) {
      if (this._alb) { this._albAdd(t); }
      if (this._art) this._artAdd(t);
      if (this._tok) this._tokAdd(t);
      if (inc) for (const name in this._views) {
        const arr = this._views[name]; if (!arr) continue;
        const cmp = VIEWS[name]; let lo = 0, hi = arr.length;
        while (lo < hi) { const m = (lo + hi) >> 1; if (cmp(this.tracks.get(arr[m]), t) < 0) lo = m + 1; else hi = m; }
        arr.splice(lo, 0, t.id);
      }
    }
    _unindex(t, inc) {
      if (this._alb) this._albDel(t);
      if (this._art) this._artDel(t);
      if (this._tok) this._tokDel(t);
      if (inc) for (const name in this._views) {
        const arr = this._views[name]; if (!arr) continue;
        const cmp = VIEWS[name]; let lo = 0, hi = arr.length;
        while (lo < hi) { const m = (lo + hi) >> 1; if (cmp(this.tracks.get(arr[m]), t) < 0) lo = m + 1; else hi = m; }
        if (arr[lo] === t.id) arr.splice(lo, 1);
        else { const i = arr.indexOf(t.id); if (i >= 0) arr.splice(i, 1); else this._views[name] = null; }   // inconsistent -> rebuild lazily
      }
    }

    // ───────────────────────────── sorted views ─────────────────────────────
    /** Ids in the given order: 'title' | 'artist' | 'album' | 'recent' | 'played'. Read-only; do not mutate. */
    sortedIds(view) {
      const cmp = VIEWS[view];
      if (!cmp) throw new Error('unknown view: ' + view);
      let v = this._views[view];
      if (!v) { const arr = Array.from(this.tracks.values()); arr.sort(cmp); v = this._views[view] = arr.map(t => t.id); }
      return v;
    }
    /** Tracks in the given order (array cached until the next change). */
    sorted(view) {
      const hit = this._mapped[view]; if (hit) return hit;
      return (this._mapped[view] = this.sortedIds(view).map(id => this.tracks.get(id)));
    }

    // ───────────────────────────── albums ─────────────────────────────
    _ensureAlbums() {
      if (this._alb) return this._alb;
      const m = new Map();
      for (const t of this.tracks.values()) { const k = t.albumKey || ''; let s = m.get(k); if (!s) m.set(k, s = new Set()); s.add(t.id); }
      this._albCache = new Map(); this._albList = null;
      return (this._alb = m);
    }
    _albAdd(t) { const k = t.albumKey || ''; let s = this._alb.get(k); if (!s) this._alb.set(k, s = new Set()); s.add(t.id); this._albCache.delete(k); this._albList = null; }
    _albDel(t) {
      const k = t.albumKey || ''; const s = this._alb.get(k);
      if (s) { s.delete(t.id); if (!s.size) this._alb.delete(k); }
      this._albCache.delete(k); this._albList = null;
    }
    /** Album summary {key,title,artist,year,art,count,missing,duration,trackIds} or null. Computed lazily per dirty album. */
    album(key) {
      const set = this._ensureAlbums().get(key); if (!set) return null;
      let a = this._albCache.get(key); if (a) return a;
      const ts = Array.from(set, id => this.tracks.get(id)).sort(albumOrd);
      const first = ts[0];
      let year = null, duration = 0, missing = 0, art = null, albumArtist = null;
      for (const t of ts) {
        if (t.year > 0 && (year == null || t.year < year)) year = t.year;
        duration += t.duration || 0;
        if (t.state === 'missing') missing++;
        if (art == null && t.art) art = t.art;
        if (albumArtist == null && t.albumArtist) albumArtist = t.albumArtist;
      }
      a = Object.freeze({
        key, title: first.album || 'Unknown Album', artist: albumArtist || first.artists[0] || first.artist || 'Unknown Artist',
        year, art, count: ts.length, missing, duration, trackIds: Object.freeze(ts.map(t => t.id))
      });
      this._albCache.set(key, a);
      return a;
    }
    albumTracks(key) { const a = this.album(key); return a ? a.trackIds.map(id => this.tracks.get(id)) : []; }
    /** All albums, ordered by title then key. */
    albums() {
      if (this._albList) return this._albList;
      const out = [];
      for (const k of this._ensureAlbums().keys()) out.push(this.album(k));
      out.sort((a, b) => cmpStr(norm(a.title), norm(b.title)) || cmpStr(a.key, b.key));
      return (this._albList = out);
    }

    // ───────────────────────────── artists ─────────────────────────────
    _ensureArtists() {
      if (this._art) return this._art;
      this._art = new Map(); this._artName = new Map(); this._artList = null;
      for (const t of this.tracks.values()) this._artAdd(t);
      return this._art;
    }
    _artAdd(t) {
      for (const name of t.artists) {
        const k = norm(name); if (!k) continue;
        let s = this._art.get(k); if (!s) { this._art.set(k, s = new Set()); this._artName.set(k, name); }
        s.add(t.id);
      }
      this._artList = null;
    }
    _artDel(t) {
      for (const name of t.artists) {
        const k = norm(name); if (!k) continue;
        const s = this._art.get(k);
        if (s) { s.delete(t.id); if (!s.size) { this._art.delete(k); this._artName.delete(k); } }
      }
      this._artList = null;
    }
    /** [{key, name, count}] ordered by key. */
    artists() {
      if (this._artList) return this._artList;
      const idx = this._ensureArtists(); const out = [];
      for (const [k, s] of idx) out.push({ key: k, name: this._artName.get(k), count: s.size });
      out.sort((a, b) => cmpStr(a.key, b.key));
      return (this._artList = out);
    }
    /** {key,name,trackIds (album order),albumKeys} for one artist (name or key), or null. */
    artist(nameOrKey) {
      const k = norm(nameOrKey), s = this._ensureArtists().get(k); if (!s) return null;
      const ts = Array.from(s, id => this.tracks.get(id)).sort(VIEWS.album);
      return { key: k, name: this._artName.get(k), trackIds: ts.map(t => t.id), albumKeys: Array.from(new Set(ts.map(t => t.albumKey))) };
    }
    /** Tracks credited to ALL ('and') or ANY ('or') of the given artists, in album order. Iterates the smallest set. */
    tracksByArtists(names, mode) {
      const idx = this._ensureArtists();
      const keys = Array.from(new Set((names || []).map(norm).filter(Boolean)));
      if (!keys.length) return [];
      let ids;
      if (mode === 'and') {
        const sets = keys.map(k => idx.get(k));
        if (sets.some(s => !s)) return [];
        sets.sort((a, b) => a.size - b.size);
        ids = []; for (const id of sets[0]) { let ok = true; for (let i = 1; i < sets.length; i++) if (!sets[i].has(id)) { ok = false; break; } if (ok) ids.push(id); }
      } else {
        const u = new Set(); for (const k of keys) { const s = idx.get(k); if (s) for (const id of s) u.add(id); }
        ids = Array.from(u);
      }
      return ids.map(id => this.tracks.get(id)).sort(VIEWS.album);
    }

    // ───────────────────────────── search ─────────────────────────────
    _ensureSearch() {
      if (this._tok) return this._tok;
      const post = new Map();
      for (const t of this.tracks.values()) for (const tok of tokensOf(t)) { let s = post.get(tok); if (!s) post.set(tok, s = new Set()); s.add(t.id); }
      return (this._tok = { post, arr: Array.from(post.keys()).sort(), dirty: false, inserts: 0, stale: 0 });
    }
    _tokAdd(t) {
      const k = this._tok;
      for (const tok of tokensOf(t)) {
        let s = k.post.get(tok);
        if (!s) {
          k.post.set(tok, s = new Set());
          if (k.dirty) k.arr.push(tok);
          else if (++k.inserts <= 64) insertSorted(k.arr, tok);      // few new tokens: binary insert
          else { k.arr.push(tok); k.dirty = true; }                  // many: append now, sort once at the next search
        } else if (s.size === 0) k.stale--;
        s.add(t.id);
      }
    }
    _tokDel(t) {
      const k = this._tok;
      for (const tok of tokensOf(t)) { const s = k.post.get(tok); if (s && s.delete(t.id) && s.size === 0) k.stale++; }
    }
    _sortTokens(k) { if (k.dirty) { k.arr.sort(); k.dirty = false; } k.inserts = 0; }
    /** Stale tokens (empty postings) are harmless; drop them once they are a large share of the array. */
    _compactTokens(force) {
      const k = this._tok;
      if (!force && !(k.stale > 256 && k.stale * 2 > k.arr.length)) return;
      this._sortTokens(k);
      k.arr = k.arr.filter(tok => { const s = k.post.get(tok); if (s && s.size) return true; k.post.delete(tok); return false; });
      k.stale = 0;
    }

    /**
     * Ranked search. Every query token must match (AND): as a token prefix; in libraries <= ~400 tracks also as a
     * substring. Ranking: exact token (3) > prefix (2) > substring (1) per token, + title-prefix bonus;
     * ties by title then id. Returns tracks (missing ones included, greyed by the UI).
     */
    search(query, opts) {
      const limit = (opts && opts.limit) || 100;
      const nq = norm(query); if (!nq) return [];
      const qt = Array.from(new Set(tokenizeNorm(nq)));
      const small = this.tracks.size <= SUBSTRING_MAX;
      let cand;
      if (small) cand = this.tracks.values();
      else {
        const k = this._ensureSearch(); this._sortTokens(k);
        let best = null, bestSize = Infinity;
        for (const q of qt) {
          const lo = lowerBound(k.arr, q); let hi = lo, size = 0;
          while (hi < k.arr.length && k.arr[hi].startsWith(q)) { const s = k.post.get(k.arr[hi]); if (s) size += s.size; hi++; }
          if (size === 0) return [];
          if (size < bestSize) { bestSize = size; best = { lo, hi }; }
        }
        const u = new Set();
        for (let i = best.lo; i < best.hi; i++) { const s = k.post.get(k.arr[i]); if (s) for (const id of s) u.add(id); }
        cand = (function* (tracks) { for (const id of u) { const t = tracks.get(id); if (t) yield t; } })(this.tracks);
      }
      const hits = [];
      for (const t of cand) {
        const sc = this._score(t, qt, nq, small);
        if (sc >= 0) hits.push({ t, sc, nt: infoOf(t).nt });
      }
      hits.sort((a, b) => b.sc - a.sc || cmpStr(a.nt, b.nt) || cmpStr(a.t.id, b.t.id));
      if (hits.length > limit) hits.length = limit;
      return hits.map(h => h.t);
    }
    _score(t, qt, nq, substr) {
      const toks = tokensOf(t), info = infoOf(t);
      let score = 0;
      for (const q of qt) {
        let lvl = 0;
        for (const tok of toks) { if (tok === q) { lvl = 3; break; } if (lvl < 2 && tok.startsWith(q)) lvl = 2; }
        if (!lvl && substr && info.hay.indexOf(q) >= 0) lvl = 1;
        if (!lvl) return -1;
        score += lvl;
      }
      if (info.nt === nq) score += 6; else if (info.nt.startsWith(nq)) score += 4; else if (info.nt.startsWith(qt[0])) score += 2;
      return score;
    }

    // ───────────────────────────── optimistic changes (local only; the real delta always wins) ─────────────────────────────
    /**
     * Apply display fields right away. Null / blank values (= "reset to tag") are skipped. albumKey / artists cannot be
     * computed here without the Kotlin rules, so they only change if a `derive(newTrack, oldTrack, patch) -> extraFields`
     * hook is given. Returns {applied, rollback()}; rollback only touches tracks still holding the object we installed.
     */
    optimisticEdit(ids, patch, derive) {
      const clean = {};
      for (const k of EDIT_TEXT) { const v = patch && patch[k]; if (typeof v === 'string' && v.trim()) clean[k] = v; }
      for (const k of EDIT_NUM) { const v = patch && patch[k]; if (v != null && v !== '' && isFinite(Number(v))) clean[k] = Number(v); }
      const olds = new Map(), news = [];
      for (const id of ids || []) {
        const old = this.tracks.get(id); if (!old || olds.has(id)) continue;
        const nt = Object.assign({}, old, clean);
        if (derive) { const x = derive(nt, old, clean); if (x) Object.assign(nt, x); }
        olds.set(id, old); news.push(own(nt));
      }
      if (!news.length) return { applied: 0, rollback() { return 0; } };
      this._mutate(news, []);
      this._notify({ type: 'local', updated: news.map(t => t.id), removed: [] });
      const installed = new Map(news.map(t => [t.id, t]));
      const self = this;
      return {
        applied: news.length,
        rollback() {
          const back = [];
          for (const [id, inst] of installed) if (self.tracks.get(id) === inst) back.push(olds.get(id));
          installed.clear();
          if (back.length) { self._mutate(back, []); self._notify({ type: 'local', updated: back.map(t => t.id), removed: [] }); }
          return back.length;
        }
      };
    }

    /** Hide tracks locally right away. rollback() brings back only ids that no later delta touched. */
    optimisticHide(ids) {
      const token = {}, gone = [];
      for (const id of ids || []) { const o = this.tracks.get(id); if (o) { gone.push(id); this._hidden.set(id, { obj: o, token }); } }
      if (!gone.length) return { applied: 0, rollback() { return 0; } };
      this._mutate([], gone);
      this._notify({ type: 'local', updated: [], removed: gone.slice() });
      const self = this;
      return {
        applied: gone.length,
        rollback() {
          const back = [];
          for (const id of gone) { const h = self._hidden.get(id); if (h && h.token === token && !self.tracks.has(id)) { back.push(h.obj); self._hidden.delete(id); } }
          if (back.length) { self._mutate(back, []); self._notify({ type: 'local', updated: back.map(t => t.id), removed: [] }); }
          return back.length;
        }
      };
    }

    // ───────────────────────────── covers + lyrics (LRU) ─────────────────────────────
    /** 800 px cover url (plugin getArt), cached; thumbnails need no call: see coverUrl(). */
    fullCover(t, size) {
      size = size || 800;
      if (!t || !t.art) return Promise.resolve(null);
      const key = t.art + '@' + size, hit = this.covers.get(key);
      if (hit !== undefined) return Promise.resolve(hit);
      const fl = this._inflight.get(key); if (fl) return fl;
      const LM = this._lm; if (!LM || !LM.getArt) return Promise.resolve(null);
      const p = Promise.resolve(LM.getArt({ key: t.art, size, src: t.src })).then(r => {
        const u = (r && r.url) || null; if (u) this.covers.set(key, u); return u;
      }).finally(() => this._inflight.delete(key));
      this._inflight.set(key, p);
      return p;
    }
    /** `{kind:'lrc',lines}` | `{kind:'text',text}` | `{kind:'none'}`; cached, dropped when the track's lyrics kind changes. */
    lyrics(tOrId) {
      const id = typeof tOrId === 'string' ? tOrId : tOrId && tOrId.id;
      const t = this.tracks.get(id);
      if (!t || !t.lyrics || t.lyrics === 'none') return Promise.resolve({ kind: 'none' });
      const hit = this.lyricsCache.get(id);
      if (hit && hit.kind === t.lyrics) return Promise.resolve(hit.value);
      const LM = this._lm; if (!LM || !LM.getLyrics) return Promise.resolve({ kind: 'none' });
      const kind = t.lyrics;
      return Promise.resolve(LM.getLyrics({ id })).then(v => { this.lyricsCache.set(id, { kind, value: v }); return v; });
    }
    invalidateLyrics(id) { this.lyricsCache.delete(id); }

    // ───────────────────────────── plugin glue ─────────────────────────────
    _need() { if (!this._lm) throw new Error('LibraryStore: not attached to the LocalMusic plugin'); return this._lm; }

    /**
     * open() -> snapshot (fetch snapshotUrl, fallback LM.snapshot()) -> load(); then live `libraryChanged` deltas.
     * Resolves with the open() info plus {count, seq}. opts.fetchJson(url) overrides the fetch (tests / non-WebView).
     */
    async attach(LM, opts) {
      if (opts) Object.assign(this.opts, opts);
      this._lm = LM;
      this.beginLoad();                                   // events that arrive while we fetch are buffered
      if (typeof LM.addListener === 'function') {
        const keep = h => { this._handles.push(h); };
        keep(LM.addListener('libraryChanged', ev => {
          const r = this.applyDelta(ev);
          if (r.gap || r.reload) this.resync().catch(e => this._warn('resync failed', e));
        }));
        keep(LM.addListener('scanProgress', ev => this._notify(Object.assign({ type: 'scanProgress' }, ev))));
        keep(LM.addListener('trashChanged', ev => this._notify({ type: 'trash', count: ev && ev.count })));
      }
      return this.resync();
    }
    async detach() {
      for (const h of this._handles.splice(0)) { try { const hh = await h; if (hh && hh.remove) await hh.remove(); } catch (e) { /* ignore */ } }
      this._lm = null;
    }

    /** Re-open and re-fetch the snapshot. Serialized: at most one running + one waiting; extra calls share the waiting one. */
    resync() {
      if (this._rsNext) return this._rsNext;
      const prev = this._rsCur;
      const start = () => { this._rsNext = null; const p = this._doResync(); this._rsCur = p; return p; };
      let p;
      if (prev) { p = prev.then(start, start); this._rsNext = p; } else p = start();
      return p;
    }
    async _doResync() {
      const LM = this._need();
      this.beginLoad();
      try {
        let info, res;
        for (let attempt = 0; attempt < 3; attempt++) {
          info = await LM.open();
          if (info && info.artUrl != null) this.artUrl = info.artUrl;
          const snap = await this._fetchSnapshot(LM, info);
          res = this.load(snap);
          if (!res.needResync) break;
          this.beginLoad();                               // a hole in the buffered events: go round again
        }
        this._abortLoad();
        this.info = info || null;
        return Object.assign({}, info, { count: res.count, seq: this.seq, needResync: !!res.needResync });
      } catch (e) { this._abortLoad(); throw e; }
    }
    async _fetchSnapshot(LM, info) {
      const fj = this.opts.fetchJson || (typeof fetch === 'function'
        ? (u => fetch(u, { cache: 'no-store' }).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }))
        : null);
      if (fj && info && info.snapshotUrl) {
        try { const s = await fj(info.snapshotUrl); if (s && Array.isArray(s.tracks)) return s; throw new Error('bad snapshot shape'); }
        catch (e) { this._warn('snapshotUrl fetch failed, using LM.snapshot()', e); }
      }
      return LM.snapshot();
    }

    // thin plugin wrappers (optimistic where it is safe); deltas arrive through the listener
    async edit(ids, patch, derive) {
      const LM = this._need(), o = this.optimisticEdit(ids, patch, derive);
      try { return await LM.editTracks({ ids, patch }); } catch (e) { o.rollback(); throw e; }
    }
    resetEdits(ids) { return this._need().resetEdits({ ids }); }
    async hide(ids) {
      const LM = this._need(), o = this.optimisticHide(ids);
      try { return await LM.removeTracks({ ids, mode: 'hide' }); } catch (e) { o.rollback(); throw e; }
    }
    async hideAlbum(albumKey) {
      const LM = this._need(), set = this._ensureAlbums().get(albumKey), o = this.optimisticHide(set ? Array.from(set) : []);
      try { return await LM.removeAlbum({ albumKey, mode: 'hide' }); } catch (e) { o.rollback(); throw e; }
    }
    /** the files are gone: delete the records from library.db (no Trash, no tombstone) */
    forget(ids) { return this._need().removeTracks({ ids, mode: 'forget' }); }
    deleteFiles(ids) { return this._need().removeTracks({ ids, mode: 'deleteFile' }); }
    deleteAlbumFiles(albumKey) { return this._need().removeAlbum({ albumKey, mode: 'deleteFile' }); }
    restore(ids) { return this._need().restoreTracks({ ids }); }
    notePlayed(id) { return this._need().notePlayed({ id }); }
    scan(mode) { return this._need().scan({ mode: mode === 'full' ? 'full' : 'auto' }); }
    async saveLyrics(id, text) { const r = await this._need().saveLyrics({ id, text }); this.invalidateLyrics(id); return r; }

    stats() {
      const k = this._tok;
      return {
        seq: this.seq, tracks: this.tracks.size, ver: this.ver,
        albumsBuilt: !!this._alb, artistsBuilt: !!this._art,
        tokens: k ? { n: k.arr.length, stale: k.stale, dirty: k.dirty } : null,
        views: Object.keys(this._views).filter(n => this._views[n]),
        covers: this.covers.size, lyrics: this.lyricsCache.size
      };
    }
  }

  LibraryStore.LRU = LRU;
  LibraryStore.norm = norm;
  LibraryStore.tokenize = tokenizeNorm;
  LibraryStore.VIEWS = Object.keys(VIEWS);
  return LibraryStore;
}));
