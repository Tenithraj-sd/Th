  /* ===== step 88: page transitions =====
     Detail screens (album / artist / playlist / favorites) used to swap instantly. Now opening one slides the new page in from the right while
     the old page drifts left and dims; going back slides it out to the right while the list drifts in from the left (parallax, like iOS).
     Back by finger swipe already follows the finger; its release now continues into the same reveal instead of a hard swap.
     One duration and one curve (the same as the player / queue motion). Interruptible: a new swap finishes the running one first. */
  const PT_DUR = 400, PT_EASE = 'cubic-bezier(0.32, 0.72, 0, 1)';
  let ptRun = null;
  function ptFinish() {
    if (!ptRun) return; const r = ptRun; ptRun = null; clearTimeout(r.timer);
    r.anims.forEach(a => { try { a.cancel(); } catch (e) {} });
    if (r.ghost && r.ghost.parentNode) r.ghost.remove();
    if (r.dim && r.dim.parentNode) r.dim.remove();
    if (r.pc) { r.pc.style.background = ''; r.pc.style.boxShadow = ''; r.pc.style.minHeight = ''; r.pc.style.willChange = ''; }
    pagerTrack.style.zIndex = ''; pagerTrack.style.position = '';
  }
  function ptSwap(dir, render, noGhost) {                 /* dir: 1 = going deeper (slide in from right), -1 = going back */
    ptFinish();
    const page = pagerTrack.children[currentPage], pc = page && page.querySelector('.page-content');
    const reduced = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!pc || reduced || typeof pc.animate !== 'function' || !pager.clientWidth) { render(); return false; }
    let ghost = null;
    if (!noGhost) {                                       /* a still picture of the page that is leaving */
      const pr = pager.getBoundingClientRect(), gr = page.getBoundingClientRect();
      ghost = document.createElement('div'); ghost.className = 'pt-ghost'; ghost.setAttribute('aria-hidden', 'true');
      ghost.style.cssText = 'left:' + (gr.left - pr.left) + 'px;top:' + (gr.top - pr.top) + 'px;width:' + gr.width + 'px;height:' + gr.height + 'px;z-index:' + (dir > 0 ? 0 : 2);
      const inner = pc.cloneNode(true); inner.removeAttribute('id'); inner.style.transform = 'translateY(' + (-page.scrollTop) + 'px)'; inner.style.background = 'var(--d-bg, #121212)';
      inner.querySelectorAll('[id]').forEach(n => n.removeAttribute('id'));
      ghost.appendChild(inner); const dm = document.createElement('div'); dm.className = 'pt-dim'; ghost.appendChild(dm); pager.insertBefore(ghost, pagerTrack);
    }
    render();
    const npc = (pagerTrack.children[currentPage] || page).querySelector('.page-content') || pc;
    const W = pager.clientWidth, run = ptRun = { anims: [], ghost, pc: npc, timer: 0 };
    npc.style.background = 'var(--d-bg, #121212)'; npc.style.minHeight = '100%'; npc.style.willChange = 'transform';
    pagerTrack.style.position = 'relative'; pagerTrack.style.zIndex = '1';
    const o = { duration: PT_DUR, easing: PT_EASE, fill: 'both' };
    let dim = null;                                       /* the leaving / returning page is dimmed with an opacity-animated black layer (cheap), not a filter */
    const tx = x => 'translate3d(' + x + 'px,0,0)';
    if (dir > 0) {
      npc.style.boxShadow = '-14px 0 28px rgba(0,0,0,.45)';
      run.anims.push(npc.animate([{ transform: tx(W) }, { transform: tx(0) }], o));
      if (ghost) { dim = ghost.querySelector('.pt-dim'); run.anims.push(ghost.animate([{ transform: tx(0) }, { transform: tx(-W * .28) }], o)); if (dim) run.anims.push(dim.animate([{ opacity: 0 }, { opacity: .45 }], o)); }
    } else {
      const d2 = document.createElement('div'); d2.className = 'pt-dim'; npc.appendChild(d2); run.dim = d2;
      run.anims.push(npc.animate([{ transform: tx(-W * .28) }, { transform: tx(0) }], o));
      run.anims.push(d2.animate([{ opacity: .45 }, { opacity: 0 }], o));
      if (ghost) { ghost.style.boxShadow = '-14px 0 28px rgba(0,0,0,.45)'; run.anims.push(ghost.animate([{ transform: tx(0) }, { transform: tx(W) }], o)); }
    }
    run.anims[0].onfinish = ptFinish; run.timer = setTimeout(ptFinish, PT_DUR + 400);
    return true;
  }
