/*@@PLAYER*/
  /* ===== MOTION (step 62) =====================================================================================================
     ONE duration (MO_DUR) and ONE curve (MO_EASE) for every surface: mini bar <-> player page, queue handle <-> queue page, and the
     queue shuffle. Opening = the mini bar / the queue handle GROWS into the page (clip-path expand) while the cover flies from the mini
     art to the big cover (a real shared element, same pixels, same radius). Closing = the same thing backwards, with the same curve.
     Only compositor-friendly props are used for content (opacity + transform); playback and UI position are never touched.
     Every move is interruptible: a second tap / swipe while one is running reverses it from where it is (no snap, no restart). */
  const MO_DUR = 460, MO_EASE = 'cubic-bezier(0.32, 0.72, 0, 1)';
  const moReduced = () => !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const moSlots = {};
  const SHUFFLE_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/><line x1="4" y1="4" x2="9" y2="9"/></svg>';
  const moPx = v => Math.round(v * 100) / 100;
  const moRel = (r, o) => ({ l: r.left - o.left, t: r.top - o.top, r: r.right - o.left, b: r.bottom - o.top, w: r.width, h: r.height });
  const moRad = el => parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0;
  const moSeq = (open, a, b) => open ? [a, b] : [b, a];
  function moStart(name, dir, make, done) {
    const cur = moSlots[name];
    if (cur && !cur.fin) {                                  /* a move is running: turn it around from where it is */
      if (cur.dir === dir) return;
      cur.dir = dir; cur.anims.forEach(a => { try { a.reverse(); } catch (e) {} });
      return;
    }
    const slot = moSlots[name] = { dir, anims: [], fin: false, timer: 0 };
    const finish = () => {
      if (slot.fin) return; slot.fin = true; clearTimeout(slot.timer);
      slot.anims.forEach(a => { try { a.cancel(); } catch (e) {} });
      try { done(slot.dir, slot); } catch (e) {}
    };
    let list = [];
    if (!moReduced() && typeof Element.prototype.animate === 'function') { try { list = make(dir, slot) || []; } catch (e) { list = []; } }
    if (!list.length) { finish(); return; }
    list.forEach(item => { slot.anims.push(item[0].animate(item[1], Object.assign({ duration: MO_DUR, easing: MO_EASE, fill: 'both' }, item[2] || {}))); });
    slot.anims[0].onfinish = finish;                        /* [0] is always the full-length clip animation */
    slot.timer = setTimeout(finish, MO_DUR + 500);          /* safety net: a cancelled animation must never leave the page half open */
  }
  /* content of a page: fades and rises (open) / drops and fades (close); everything ends together with the clip */
  function moContent(open, ids, opts) {
    const o = Object.assign({ rise: 44, step: 14, base: 18, closeDur: 300 }, opts || {}), out = [];
    ids.forEach((id, i) => {
      const el = typeof id === 'string' ? $(id) : id; if (!el) return;
      const rise = 'translateY(' + o.rise + 'px)', rest = 'translateY(0px)';
      if (open) { const d = o.base + i * o.step; out.push([el, [{ opacity: 0, transform: rise }, { opacity: 1, transform: rest }], { delay: d, duration: MO_DUR - d }]); }
      else out.push([el, [{ opacity: 1, transform: rest }, { opacity: 0, transform: rise }], { duration: o.closeDur }]);
    });
    return out;
  }
  const moFade = open => open ? [{ opacity: 0 }, { opacity: 1, offset: .3 }, { opacity: 1 }] : [{ opacity: 1 }, { opacity: 1, offset: .7 }, { opacity: 0 }];

  /* ---- mini player <-> player page ---- */
  function moPlayerMake(dir, slot) {
    const P = playerOverlay, open = dir === 'open', host = phone;
    const hr = host.getBoundingClientRect(), pr = P.getBoundingClientRect(), W = pr.width, H = pr.height;
    const miniArt = $('miniArt');
    let mr = miniPlayer.getBoundingClientRect(), ar = miniArt.getBoundingClientRect();
    if (!miniPlayer.classList.contains('show') || mr.width < 20 || ar.width < 8) {      /* no mini bar on screen: grow from where it sits when shown */
      mr = { left: hr.left + 12, right: hr.right - 12, top: hr.bottom - 86, bottom: hr.bottom - 12, width: hr.width - 24, height: 74 };
      ar = { left: mr.left + 10, right: mr.left + 62, top: mr.top + 11, bottom: mr.top + 63, width: 52, height: 52 };
    }
    const cr = mediaCard.getBoundingClientRect();
    if (!(cr.width > 8 && cr.height > 8 && W > 0 && H > 0)) return [];
    const m = moRel(mr, pr), rm = moRad(miniPlayer) || 28;
    const clip = (t, r, b, l, rad) => 'inset(' + moPx(Math.max(0, t)) + 'px ' + moPx(Math.max(0, r)) + 'px ' + moPx(Math.max(0, b)) + 'px ' + moPx(Math.max(0, l)) + 'px round ' + rad + 'px)';
    const c0 = clip(m.t, W - m.r, H - m.b, m.l, rm), c1 = clip(0, 0, 0, 0, 0);
    const lyr = mediaCard.classList.contains('show-lyrics'); slot.lyr = lyr;
    /* the cover: a clone that flies above everything, then hands over to the real card in the same frame */
    const fly = document.createElement('div'); fly.className = 'yo-fly'; fly.setAttribute('aria-hidden', 'true');
    const img = document.createElement('img'); img.alt = ''; img.draggable = false; img.src = $('albumArt').currentSrc || $('albumArt').src;
    if (phone.classList.contains('playing')) img.style.transform = 'scale(1.04)';
    fly.appendChild(img);
    const cl = moRel(cr, hr);
    fly.style.left = cl.l + 'px'; fly.style.top = cl.t + 'px'; fly.style.width = cl.w + 'px'; fly.style.height = cl.h + 'px';
    host.appendChild(fly); slot.fly = fly;
    if (!(lyr && !open)) P.classList.add('yo-flying'); miniPlayer.classList.add('yo-art-hide');
    const sx = ar.width / cr.width, sy = ar.height / cr.height, r0 = moRad(miniArt), r1 = moRad(mediaCard) || 20;
    const fa = { transform: 'translate(' + moPx(ar.left - cr.left) + 'px, ' + moPx(ar.top - cr.top) + 'px) scale(' + sx + ', ' + sy + ')', borderRadius: moPx(r0 / sx) + 'px / ' + moPx(r0 / sy) + 'px', boxShadow: '0 0 0 rgba(0,0,0,0)' };
    const fb = { transform: 'translate(0px, 0px) scale(1, 1)', borderRadius: r1 + 'px', boxShadow: '0 10px 30px rgba(0,0,0,.5)' };
    let flyFrames = moSeq(open, fa, fb);
    const list = [
      [P, moSeq(open, { clipPath: c0 }, { clipPath: c1 })],                      /* [0]: the page grows out of / shrinks into the mini bar */
      [P, moFade(open), { easing: 'linear' }],
      [fly, flyFrames]
    ];
    if (lyr && !open) {                                                        /* lyrics showing: cross-fade to the cover while it flies down */
      flyFrames = [Object.assign({ opacity: 0, offset: 0 }, fb), { opacity: 1, offset: .25 }, Object.assign({ opacity: 1, offset: 1 }, fa)];
      list[2] = [fly, flyFrames];
      list.push([mediaCard, [{ opacity: 1 }, { opacity: 0, offset: .25 }, { opacity: 0 }], { easing: 'linear' }]);
    }
    return list.concat(moContent(open, ['topDragHandle', 'trackInfo', 'progressSection', 'mainControls', 'extraActions', 'queuePeek']));
  }
  function moPlayerDone(dir, slot) {
    if (slot.fly) slot.fly.remove();
    playerOverlay.classList.remove('yo-flying', 'yo-anim');
    miniPlayer.classList.remove('yo-art-hide');
    if (dir === 'open' && slot.lyr && typeof Element.prototype.animate === 'function') {      /* landed on the lyrics card: fade the lyrics in over the cover */
      const o = { duration: 240, easing: 'ease-out' };
      try { lyricsView.animate([{ opacity: 0 }, { opacity: 1 }], o); $('artView').animate([{ opacity: 1 }, { opacity: 0 }], o); } catch (e) {}
    }
  }
  function openPlayer() {
    selExit();
    if (playerOverlay.classList.contains('open')) return;
    hideSearchResults();
    mainPlayer.style.transform = '';
    mainPlayer.style.opacity = '';
    playerOverlay.classList.remove('closed');
    playerOverlay.classList.add('open', 'yo-anim');
    buzz(10);
    moStart('player', 'open', moPlayerMake, moPlayerDone);
    if (store.settings.lyricsDefault && !mediaCard.classList.contains('show-lyrics')) setTimeout(() => { if (!mediaCard.classList.contains('show-lyrics')) $('roundToggle').click(); }, 60);
  }
  function closePlayer() {
    closeQueue(true);                                  /* the queue is part of the player: it goes away at once, then the page shrinks into the mini bar */
    if (!playerOverlay.classList.contains('open')) return;
    playerOverlay.classList.remove('open');
    playerOverlay.classList.add('closed', 'yo-anim');
    moStart('player', 'close', moPlayerMake, moPlayerDone);
  }
/*@@QUEUE_OPEN*/
  /* ---- queue handle <-> queue page (same duration, same curve, same expand / collapse) ---- */
  function moQueueMake(dir, slot) {
    const P = queuePanel, open = dir === 'open';
    const pr = P.getBoundingClientRect(), W = pr.width, H = pr.height;
    if (!(W > 0 && H > 0)) return [];
    let pk = $('queuePeek').getBoundingClientRect();
    if (!(pk.width > 20 && pk.height > 8)) pk = { left: pr.left, right: pr.right, top: pr.bottom - 64, bottom: pr.bottom };
    const clip = (t, r, b, l, rt, rb) => 'inset(' + moPx(t) + 'px ' + moPx(r) + 'px ' + moPx(b) + 'px ' + moPx(l) + 'px round ' + rt + 'px ' + rt + 'px ' + rb + 'px ' + rb + 'px)';
    const cl = v => Math.max(0, v);
    const c0 = clip(cl(pk.top - pr.top), cl(pr.right - pk.right), cl(pr.bottom - pk.bottom), cl(pk.left - pr.left), 32, 0);
    const c1 = clip(-48, 0, 0, 0, 24, 0);             /* -48px on top: the panel's own shadow is not cut off when the clip is removed at the end */
    const d = slot.drag || 0;
    const a = open ? [{ clipPath: c0 }, { clipPath: c1 }] : [{ clipPath: c1, transform: 'translateY(' + moPx(d) + 'px)' }, { clipPath: c0, transform: 'translateY(0px)' }];
    return [
      [P, a],                                                                   /* [0] */
      [P, moFade(open), { easing: 'linear' }],
      [queueBackdrop, moSeq(open, { opacity: 0 }, { opacity: 1 })]
    ].concat(moContent(open, ['queueHeader', 'queueNow', 'queueList'], { rise: 36, step: 24, base: 30 }));
  }
  function moQueueDone() {
    queuePanel.classList.remove('yo-anim'); queueBackdrop.classList.remove('yo-anim');
  }
  function openQueue() {
    selExit();
    if (queuePanel.classList.contains('open')) { renderQueue(); scrollQueueToCurrent(); return; }
    queuePanel.style.transform = '';
    queuePanel.classList.add('open', 'yo-anim');
    queueBackdrop.classList.add('show', 'yo-anim'); phone.classList.add('queue-open');
    buzz(10);
    moStart('queue', 'open', moQueueMake, moQueueDone);
    requestAnimationFrame(() => setTimeout(() => {          /* let the first animation frame paint, then build the rows (a long queue used to freeze the opening) */
      if (!queuePanel.classList.contains('open')) return;
      renderQueue(); scrollQueueToCurrent();
    }, 0));
  }

  /* ---- SHUFFLE: the deck is riffled. Every visible row lifts off its old place, fans out a little (alternating sides, slight tilt,
          soft shadow) and settles into its new place. Same duration and curve as the page transitions; a short deal-out delay per card.
          The playing song goes on top (it stays the playing song: audio, time and play state are not touched). ---- */
  let moShuffling = false;
  function shuffleOrder(n, keep) {                  /* [keep, ...the others in random order] (Fisher-Yates); a real shuffle is never the identity order */
    const rest = []; for (let i = 0; i < n; i++) if (i !== keep) rest.push(i);
    const isId = () => keep === 0 && rest.every((v, k) => v === k + 1);
    let tries = 0;
    do {
      for (let i = rest.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); const t = rest[i]; rest[i] = rest[j]; rest[j] = t; }
    } while (rest.length > 1 && isId() && ++tries < 8);
    return [keep].concat(rest);
  }
  function shuffleQueue() {
    if (moShuffling) return;
    if (playlist.length < 2) { showToast('Nothing to shuffle'); return; }
    const order = shuffleOrder(playlist.length, idx);          /* order[k] = old index of the song that lands on row k */
    const next = order.map(i => playlist[i]);
    const searching = !!queueSearchQuery.trim();
    const wrappers = searching ? [] : [...queueList.querySelectorAll('.queue-row-wrapper')];
    const canAnimate = !moReduced() && typeof Element.prototype.animate === 'function' && queuePanel.classList.contains('open') && wrappers.length === playlist.length;
    buzz(14);
    const btn = $('queueShuffleBtn'); if (btn) { btn.classList.remove('pop'); void btn.offsetWidth; btn.classList.add('pop'); }
    let before = null, lr = null;
    if (canAnimate) { lr = queueList.getBoundingClientRect(); before = wrappers.map(w => w.getBoundingClientRect().top); }
    playlist = next; idx = 0;                                  /* the playing song is row 0; its audio keeps going */
    if (!canAnimate) { renderQueue(); scrollQueueToCurrent(); renderTab(currentPage); return; }
    const frag = document.createDocumentFragment();
    order.forEach(i => frag.appendChild(wrappers[i]));
    queueList.insertBefore(frag, $('queueTail') || null);
    refreshQueueIndices();
    queueCountEl.textContent = playlist.length; if (window.__peek) window.__peek();
    scrollQueueToCurrent();                                    /* the list starts at the next song again (pinned row = playing song) */
    const after = order.map((oi, k) => wrappers[oi].getBoundingClientRect().top);
    const lo = lr.top - 90, hi = lr.bottom + 90, moves = [];
    order.forEach((oi, k) => {
      const b = before[oi], a = after[k];
      if (!((b > lo && b < hi) || (a > lo && a < hi))) return;       /* off screen before and after: nothing to see */
      moves.push({ w: wrappers[oi], dy: b - a, k, a });
    });
    moves.sort((x, y) => x.a - y.a);
    const cap = moves.slice(0, 36);
    moShuffling = true; queueList.classList.add('yo-shuffling');
    const anims = cap.map((mv, rank) => {
      const side = mv.k % 2 ? -1 : 1, fan = side * (5 + Math.random() * 5), rot = side * (.8 + Math.random() * 1.2);
      mv.w.style.zIndex = String(40 - rank);
      return mv.w.animate([
        { transform: 'translate3d(0px, ' + moPx(mv.dy) + 'px, 0)', boxShadow: '0 0 0 rgba(0,0,0,0)', offset: 0 },
        { transform: 'translate3d(' + moPx(fan) + 'px, ' + moPx(mv.dy * .55) + 'px, 0) rotate(' + moPx(rot) + 'deg) scale(.985)', boxShadow: '0 12px 24px rgba(0,0,0,.45)', offset: .45 },
        { transform: 'translate3d(0px, 0px, 0)', boxShadow: '0 0 0 rgba(0,0,0,0)', offset: 1 }
      ], { duration: MO_DUR, easing: MO_EASE, delay: Math.min(rank * 20, 110), fill: 'backwards' });
    });
    let ended = false;
    const end = () => {
      if (ended) return; ended = true;
      cap.forEach(mv => { mv.w.style.zIndex = ''; });
      queueList.classList.remove('yo-shuffling'); moShuffling = false;
    };
    Promise.all(anims.map(a => a.finished)).then(end, end);
    setTimeout(end, MO_DUR + 110 + 400);
    showToast('Queue shuffled');
  }
  queueList.addEventListener('click', e => {                   /* capture: the row's own click (play this song) must not fire for the shuffle button */
    const b = e.target.closest && e.target.closest('.queue-shuffle-btn');
    if (!b || !queueList.contains(b)) return;
    e.stopPropagation(); e.preventDefault(); shuffleQueue();
  }, true);
  $('queueShuffleBtn').addEventListener('click', e => { e.stopPropagation(); shuffleQueue(); });
/*@@QUEUE_CLOSE*/
  function closeQueue(instant) {
    const wasOpen = queuePanel.classList.contains('open');
    const t = /translateY\(\s*(-?[\d.]+)px/.exec(queuePanel.style.transform || ''), drag = t ? Math.max(0, +t[1]) : 0;   /* a drag-to-close hands its offset to the animation */
    queuePanel.style.transform = '';
    queuePanel.classList.remove('open');
    queueBackdrop.classList.remove('show'); phone.classList.remove('queue-open');
    queuePanel.classList.add('q-notrans'); setAddBarOpen(false);       /* step 90: no fold animation inside the closing page */
    setTimeout(() => queuePanel.classList.remove('q-notrans'), 80);
    queueSearchQuery = '';
    queueSearchInput.value = '';
    queueSearchClear.classList.remove('show');
    if (!wasOpen) return;
    const cur = moSlots.queue;
    if (instant === true) {                                    /* closing together with the player page: no second animation */
      if (cur && !cur.fin) { cur.anims.forEach(a => { try { a.cancel(); } catch (e) {} }); cur.fin = true; clearTimeout(cur.timer); }
      moQueueDone(); return;
    }
    queuePanel.classList.add('yo-anim'); queueBackdrop.classList.add('yo-anim');
    moStart('queue', 'close', (dir, slot) => { slot.drag = drag; return moQueueMake(dir, slot); }, moQueueDone);
  }
